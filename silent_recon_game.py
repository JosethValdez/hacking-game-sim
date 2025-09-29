import random
import time
import sys
import os
import json

# ----------------------- CONFIGURATION ------------------------

LEADERBOARD_FILE = "leaderboard.json"
ENERGY_START = 100
TIME_LIMIT_SEC = 180  # 3 min (optional, set to 0 for no limit)
SCORE_COMPLETION = 100
SCORE_STEALTH_BONUS = 50
SCORE_ENERGY = 0.5
SCORE_TIME = 0.5

scan_types = {
    "1": {"name": "Full TCP", "risk": "High", "speed": 1.0, "stealth": 0.2, "energy": 3, "nmap_flag": "-sT"},
    "2": {"name": "SYN", "risk": "Medium", "speed": 0.8, "stealth": 0.7, "energy": 2, "nmap_flag": "-sS"},
    "3": {"name": "ICMP", "risk": "Med-High", "speed": 1.2, "stealth": 0.3, "energy": 1, "nmap_flag": "-PE"},
    "4": {"name": "Stealth", "risk": "Low", "speed": 0.3, "stealth": 0.95, "energy": 5, "nmap_flag": "-sN"},
}

timing_templates = {
    "0": {"desc": "Paranoid",   "scan_delay_ms": 1000, "max_hostgroup": 1,   "max_retries": 20, "energy": 1},
    "1": {"desc": "Sneaky",     "scan_delay_ms": 400,  "max_hostgroup": 2,   "max_retries": 12, "energy": 2},
    "2": {"desc": "Polite",     "scan_delay_ms": 200,  "max_hostgroup": 4,   "max_retries": 8,  "energy": 3},
    "3": {"desc": "Default",    "scan_delay_ms": 50,   "max_hostgroup": 10,  "max_retries": 6,  "energy": 4},
    "4": {"desc": "Aggressive", "scan_delay_ms": 10,   "max_hostgroup": 50,  "max_retries": 4,  "energy": 5},
    "5": {"desc": "Insane",     "scan_delay_ms": 0,    "max_hostgroup": 254, "max_retries": 2,  "energy": 6},
}

ids_types = {
    "1": {"name": "Corporate IDS", "base_threshold": 40, "cooldown_rate": 12, "heat_rise": 0.6, "ai": False},
    "2": {"name": "Government IDS", "base_threshold": 35, "cooldown_rate": 10, "heat_rise": 0.8, "ai": True},
    "3": {"name": "Startup IDS", "base_threshold": 30, "cooldown_rate": 15, "heat_rise": 1.0, "ai": False},
}

SUBNET = "192.168.56."
NUM_HOSTS = 254

# ----------------- UTILITY & SUPPORT FUNCTIONS ----------------

def print_scan_choices():
    print("\n--- Scan Strategy Choices ---")
    for k, v in scan_types.items():
        print(f"{k}: {v['name']} [Nmap: {v['nmap_flag']}] Risk: {v['risk']} Speed: {v['speed']} Stealth: {v['stealth']*100:.0f}% Energy/host: {v['energy']}")

def print_timing_choices():
    print("\n--- Timing Template Choices ---")
    for k, v in timing_templates.items():
        print(f"{k}: {v['desc']} Scan delay/IP: {v['scan_delay_ms']}ms Max hosts/batch: {v['max_hostgroup']} Retries: {v['max_retries']} Energy: {v['energy']}")

def print_ids_choices():
    print("\n--- IDS Types ---")
    for k, v in ids_types.items():
        print(f"{k}: {v['name']} | Sensitivity: {v['base_threshold']} | Cooldown: {v['cooldown_rate']}/turn | AI: {'Yes' if v['ai'] else 'No'}")

def generate_network():
    num_live = random.randint(12, 18)
    live_hosts = random.sample(range(1, NUM_HOSTS+1), num_live)
    hosts = {}
    for host in range(1, NUM_HOSTS+1):
        ip = f"{SUBNET}{host}"
        if host in live_hosts:
            open_ports = random.sample([22, 80, 443, 445, 3389, 8080], random.randint(1, 3))
            hosts[ip] = open_ports
        else:
            hosts[ip] = []
    return hosts

def get_percentage_discovered(network, discovered):
    total_live = sum(1 for ports in network.values() if ports)
    found = len(discovered)
    return found, total_live, (found/total_live*100 if total_live else 0)

def read_leaderboard():
    if not os.path.isfile(LEADERBOARD_FILE):
        return []
    try:
        with open(LEADERBOARD_FILE, "r") as f:
            data = f.read().strip()
            if not data:
                return []
            return json.loads(data)
    except (json.JSONDecodeError, ValueError):
        print("⚠️  Warning: leaderboard.json is corrupted. Resetting leaderboard.")
        return []

def save_leaderboard(lb):
    with open(LEADERBOARD_FILE, "w") as f:
        json.dump(lb, f, indent=2)

def update_leaderboard(name, score, time_taken, found, total, detected):
    lb = read_leaderboard()
    lb.append({"name": name, "score": score, "time": round(time_taken,1), "found": found, "total": total, "detected": detected})
    lb = sorted(lb, key=lambda x: x["score"], reverse=True)[:5]
    save_leaderboard(lb)
    return lb

def show_leaderboard():
    lb = read_leaderboard()
    if not lb:
        print("No leaderboard entries yet.")
        return
    print("\n🌐 Top Scores:")
    for i, entry in enumerate(lb, 1):
        print(f"  {i}. {entry['name']:10s} - {entry['score']} pts - {'❌' if entry['detected'] else '✅'} Detected - {entry['found']}/{entry['total']} hosts - {entry['time']}s")

def loading_bar(label, percent, width=30):
    filled = int(percent * width)
    bar = "█" * filled + "░" * (width - filled)
    return f"{label}: [{bar}] {int(percent*100)}%"

def heat_display(heat, threshold):
    percent = min(heat / max(threshold, 1), 1)
    bar = loading_bar("Heat", percent)
    if percent > 0.9:
        alert = "\033[1;31m🔥 ALERT: You are about to trigger IDS! 🔥\033[0m"
        return f"{bar}\n{alert}"
    elif percent > 0.7:
        alert = "\033[1;33m⚠️ Caution: High detection pressure! ⚠️\033[0m"
        return f"{bar}\n{alert}"
    else:
        return bar

def progress_meter(found, total_live):
    percent = found / total_live if total_live else 0
    return loading_bar("Progress", percent)

def beep():
    try:
        if sys.platform == "win32":
            import winsound
            winsound.Beep(1000, 150)
        else:
            print('\a', end='', flush=True)
    except Exception:
        pass

def scan_animation(duration=0.05):
    print("Scanning", end='', flush=True)
    time.sleep(duration)
    print(".", end='', flush=True)

# ----------------- IDS SIMULATION CLASSES ---------------------

class DynamicIDS:
    def __init__(self, ids_choice, scan_type, timing):
        self.ids_profile = ids_types[ids_choice]
        self.ai = self.ids_profile["ai"]
        self.base_threshold = self.ids_profile["base_threshold"]
        self.cooldown_rate = self.ids_profile["cooldown_rate"]
        self.heat_rise = self.ids_profile["heat_rise"]
        self.stealth_factor = scan_types[scan_type]["stealth"]
        self.risk = scan_types[scan_type]["speed"]
        self.heat = 0.0
        self.triggered = False
        self.turns = 0
        self.triggered_batches = []
        self.near_trigger_count = 0

    # Realistic: heat rises with scan delay and scan type risk
    def scan_event(self, batch_size, scan_delay_ms, scan_type_risk, batch_ips):
        risk_factor = (1000 - scan_delay_ms) / 1000.0  # Lower delay means more risk
        base_risk = scan_type_risk
        rise = batch_size * (risk_factor + base_risk) * self.heat_rise
        self.heat += rise
        threshold = self.base_threshold
        if self.ai and batch_size > threshold//2:
            self.heat += (batch_size-threshold//2) * 1.2
        if self.heat > threshold:
            self.triggered = True
            self.triggered_batches.append(batch_ips)
        elif self.heat > 0.9*threshold:
            self.near_trigger_count += 1
            return self.triggered, True, threshold
        return self.triggered, False, threshold

    def cooldown(self):
        self.heat = max(0, self.heat - self.cooldown_rate)
        self.turns += 1
        return 10  # Energy restored on cooldown

# ----------------------- MAIN GAME LOOP -----------------------

def main():
    print("🔍 Mission: Competitive Silent Recon Challenge")
    print("Enumerate all live hosts and services as fast as possible... without getting caught!")
    print("You are scored on speed, stealth, and completion.\n")

    # --- Game Setup ---
    print_ids_choices()
    ids_choice = input("Select IDS type (number): ").strip()
    while ids_choice not in ids_types:
        ids_choice = input("Invalid, choose again: ").strip()

    print_scan_choices()
    scan_type = input("Select scan type (number): ").strip()
    while scan_type not in scan_types:
        scan_type = input("Invalid, choose again: ").strip()

    print_timing_choices()
    timing = input("Select timing template (number): ").strip()
    while timing not in timing_templates:
        timing = input("Invalid, choose again: ").strip()
    template = timing_templates[timing]

    batch_size = input(f"How many IPs in each batch (1-{template['max_hostgroup']})? ").strip()
    while not batch_size.isdigit() or not (1 <= int(batch_size) <= template['max_hostgroup']):
        batch_size = input(f"Invalid, choose 1-{template['max_hostgroup']}: ").strip()
    batch_size = int(batch_size)

    randomize_order = input("Randomize scan order for extra stealth? (y/N): ").strip().lower() == 'y'
    time_limit = TIME_LIMIT_SEC if TIME_LIMIT_SEC > 0 else None

    # --- Initialize State ---
    network = generate_network()
    discovered = {}
    scanned_ips = set()
    ids = DynamicIDS(ids_choice, scan_type, timing)
    all_ips = list(network.keys())
    if randomize_order:
        random.shuffle(all_ips)
    idx = 0
    energy = ENERGY_START
    start_time = time.time()
    total_batches = 0
    found, total_live, percent = 0, sum(1 for ports in network.values() if ports), 0.0

    print(f"\nScan delay per IP: {template['scan_delay_ms']} ms   Max hosts per batch: {template['max_hostgroup']}   Max retries: {template['max_retries']}\n")

    # --- Game Loop ---
    try:
        while True:
            elapsed = time.time() - start_time
            os.system("cls" if os.name == "nt" else "clear")
            print(heat_display(ids.heat, ids.base_threshold))
            print(progress_meter(len(discovered), total_live))
            print(f"Energy: {energy:.1f} / {ENERGY_START} | Time Elapsed: {int(elapsed)}s")
            print(f"Discovered hosts: {len(discovered)} / {total_live}")

            # --- Show next batch preview ---
            next_batch = [ip for ip in all_ips[idx: idx + batch_size] if ip not in scanned_ips]
            if next_batch:
                print("\nNext batch: " + ", ".join(next_batch[:7]) + (" ..." if len(next_batch) > 7 else ""))
            else:
                print("\nNo more unscanned IPs left.")

            print("\nAction: [S]can, [C]ooldown, [Q]uit")
            action = input(">").strip().lower()
            if not action:
                continue
            if action == "q":
                print("Mission aborted.")
                break
            elif action == "c":
                restored = ids.cooldown()
                beep()
                energy = min(ENERGY_START, energy + restored)
                print(f"Cooldown phase. Heat reduced! +{restored} energy restored.")
                time.sleep(0.5)
                continue
            elif action != "s":
                print("Unknown action. Enter S, C, or Q.")
                continue

            batch = next_batch
            if not batch:
                print("No more unscanned IPs left.")
                break

            batch_speed = template["energy"] + scan_types[scan_type]["energy"]
            scan_cost = batch_size * batch_speed * 0.15
            if energy < scan_cost:
                print(f"Not enough energy ({energy:.1f}) for this batch (needs {scan_cost:.1f}). Try a smaller batch or cooldown.")
                time.sleep(1)
                continue

            print(f"\nScanning {len(batch)} hosts with {template['desc']} timing (-T{timing})...")
            detected, near_trigger, threshold = ids.scan_event(len(batch), template["scan_delay_ms"], scan_types[scan_type]["speed"], batch)
            energy -= scan_cost
            total_batches += 1

            scan_delay = template["scan_delay_ms"] / 1000.0
            for ip in batch:
                scan_animation(scan_delay)
                scanned_ips.add(ip)
                if network[ip]:
                    discovered[ip] = network[ip]
            idx += batch_size

            print("\nBatch Results:")
            for ip in batch:
                if network[ip]:
                    portlist = ', '.join(str(p) for p in network[ip])
                    print(f"  • {ip}: Open ports {portlist}")
                else:
                    print(f"  • {ip}: No response")
            time.sleep(1.2)

            if detected:
                beep()
                print("\033[1;41m🚨 IDS DETECTED YOUR SCAN. MISSION FAILED.\033[0m")
                break
            elif near_trigger:
                print("\033[1;33m⚠️  WARNING: Your detection pressure is nearly at the limit!\033[0m")
                time.sleep(1)
            else:
                print("⚠️ IDS Status: No alerts triggered. Keep going.")
                time.sleep(1)

            if len(discovered) == total_live:
                print("\n🎉 All live hosts and services discovered!")
                break

    except KeyboardInterrupt:
        print("\nInterrupted by user. Aborting mission.")

    # --- Mission End & Scoring ---
    end_time = time.time()
    elapsed = end_time - start_time
    found, total_live, percent = get_percentage_discovered(network, discovered)
    detected = ids.triggered
    completion_ratio = found / total_live if total_live else 0.0

    stealth_bonus = SCORE_STEALTH_BONUS if not detected else 0
    energy_bonus = int(energy * SCORE_ENERGY)
    time_penalty = int(elapsed * SCORE_TIME)
    completion_score = int(completion_ratio * SCORE_COMPLETION)
    score = completion_score + stealth_bonus + energy_bonus - time_penalty

    total_services = sum(len(p) for p in network.values() if p)
    discovered_services = sum(len(p) for p in discovered.values())
    service_bonus = 0
    if total_services:
        service_bonus = int((discovered_services / total_services) * 25)
        score += service_bonus

    print("\n🏁 Mission Complete")
    print(f"• Time taken: {elapsed:.1f}s")
    print(f"• Detected: {'❌' if detected else '✅'}")
    print(f"• Hosts found: {found} / {total_live}")
    print(f"• Completion: {percent:.1f}%")
    print(f"• Energy left: {energy:.1f}")
    print(f"• Services discovered bonus: {service_bonus} pts")
    print(f"• Final Score: {score}")

    # --- Show missed hosts/services ---
    missed_hosts = [ip for ip, ports in network.items() if ports and ip not in discovered]
    missed_services = sum(len(network[ip]) for ip in missed_hosts)
    if missed_hosts:
        print(f"\nMissed hosts: {len(missed_hosts)}")
        print(f"Missed services: {missed_services}")
        for ip in missed_hosts:
            print(f"  • {ip}: {', '.join(map(str, network[ip]))}")
    else:
        print("\nNo missed hosts or services. Perfect run!")

    if not detected and completion_ratio == 1 and elapsed < 75:
        print("🏅 Stealthy Master Recon Agent!")
    elif not detected:
        print("🏅 Ghost in the Wires!")
    elif detected:
        print("🏅 Busted! Try again for a flawless run.")

    name = None
    if completion_ratio == 1 and not detected:
        name = input("Enter your name for the leaderboard: ").strip() or "Anonymous"
        lb = update_leaderboard(name, score, elapsed, found, total_live, detected)
        show_leaderboard()
    else:
        print("\n(Leaderboard requires full completion & stealth. Try again!)")
        show_leaderboard()

    print("\nThanks for playing! Want to improve? Try harder IDS, smaller batches, or faster runs!")

if __name__ == "__main__":
    main()