# Silent Recon: Stealth Network Scanning Game

**Silent Recon** is a command-line learning game where you play as a stealthy network recon operator.  
Your mission: enumerate all live hosts and their open services on a simulated subnet, without being detected by a dynamic Intrusion Detection System (IDS).

## Game Features

- **Scan Strategies**: Pick from various scan types (Stealth, SYN, ICMP, etc.) and timing templates (-T0 to -T5, modeled after Nmap).
- **IDS Risk Mechanic**: A dynamic IDS tracks your scanning pressure and can lock you out if you scan too aggressively.
- **Energy & Heat**: Each scan costs energy and raises your "heat" meter. Cooldowns lower heat *and* restore energy.
- **Batch Preview**: See which IPs will be scanned next before committing.
- **Visual Feedback**: Progress and heat bars update live.
- **Endgame Feedback**: See which hosts/services you missed.
- **Leaderboard**: High scores are saved locally.

## How to Play

1. **Clone or download this repo.**
2. **Run the game:**  
   ```
   python silent_recon_game.py
   ```
3. **Choose your scan, timing template, and batch size.**
4. **Each turn:**  
   - Preview the next batch.
   - Choose to scan, cooldown, or quit.
   - Watch your heat and energy meters!
   - Use cooldowns to reduce heat and restore energy.
5. **Win by discovering all live hosts/services without being detected!**

## Parameter Guide

- **Scan Type:** Determines how stealthy and fast your scans are.
- **Timing Template (-T):** Controls scan speed, parallelism, and IDS risk.
- **Batch Size:** Number of IPs you scan at once (higher = riskier, but faster).
- **Cooldown:** Reduces detection risk ("heat") and restores energy.
- **Heat Bar:** Shows your current detection risk. If it gets too high, the IDS will catch you!
- **Energy Bar:** Shows your remaining scan energy. You need energy to scan; cooldown restores some.

## Example Output

See `sample_run.txt` for a full sample playthrough.

## Tips

- Small batches, plenty of cooldowns, and stealthy scans help you win.
- Aggressive scans/timing let you scan faster, but risk detection.
- Watch the feedback after each batch and adjust your strategy.

## Troubleshooting

- Requires Python 3.6+.
- The leaderboard is saved in `leaderboard.json` in the same directory.
- If colors or beep do not work, try in a different terminal.

## License

MIT