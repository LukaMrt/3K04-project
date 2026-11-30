# D3 Demo Script (not part of the PDF)

Running order, live scenarios, fallback and boundary questions for the D3 demo (issue #85). Lab L05, ITB 236. The TAs choose who answers each question: every member must be able to present every block.

**One line on what is integrated** (say it before the live part, and again if asked):

> Dispenses, alarms, the link drop and the maintenance command cross the real interface between the two parts; the remote unlock is left out on purpose (D3-D-02), configurations were only tested with a stand-in, and the link runs over HTTP instead of HTTPS.

## 1. Before the TAs arrive (15 min)

The system must **already be running** when the TAs arrive, on the presenting machine.

1. Monitoring System, from a clean database:
   ```sh
   cd monitoring
   node ace migration:fresh --seed
   npm run dev
   ```
   Open http://localhost:3333 and sign in as **Technician** (demo account button). Keep the dashboard on screen.
2. ADC, in a second terminal:
   ```sh
   cd adc
   python connected_gui.py --monitor http://localhost:3333 --port 8701 --label "ADC West 214" --floor 2
   ```
   The window title shows "Monitoring: connected"; on the dashboard, the ADC is **ONLINE**, floor 2, with its inventory. The ADC starts with its demonstration stock at every launch.
3. Open the PDF (`build/deliverable-3.pdf`) on the pages of the FMEA tables, and have `integration-test-scenarios.md` at hand.
4. Arrange the screen: ADC window on the left, dashboard on the right, so both sides of every scenario are visible at once.

ADC accounts: `nurse1` / `Nurse123!!!` (Level 1), `pharm1` / `Pharm123!!!` (Level 2), `admin1` / `Admin123!!!` (Level 3).

## 2. Running order (about 25 min)

| # | Block | Time | Support | Points to make |
| --- | --- | --- | --- | --- |
| 1 | Introduction | 1 min | PDF §1 | The two parts, who built what, the one line above. |
| 2 | FMEA - ADC | 3 min | PDF §2.1-2.2 | Bottom-up from the five safety-critical functions; walk F-ADC-02 (unauthorized access → overdose or diversion) down to SR-ADC-02; F-ADC-05/06 were found in the code while preparing the integration. |
| 3 | FMEA - Monitoring System | 3 min | PDF §2.3-2.4 | Walk F-MON-01 (dead cabinet shown ONLINE → delayed treatment) down to SR-MON-01; no RPN column, rows ordered by function, every system effect names a harm. |
| 4 | Testing plan - ADC | 3 min | PDF §3.1-3.3 | Criterion per module; MC/DC on the `pending OR open` guard (T-ADC-01/09/10); boundaries stock 0/1 and 10/11; `FakeMonitoring` replaces the Monitoring System (200, 404, 5xx, timeout); 89/89 tests pass. |
| 5 | Testing plan - Monitoring System | 3 min | PDF §3.4-3.6 | MC/DC on the identifier check of `readDeliveryAnswer()` (T-MON-10/11/12); 44/45 s and 75 s boundaries with `ManualClock`; bottom-up along USES; `FakeAdc` replaces the ADC; 130/130 tests pass. |
| 6 | Integration plan | 2 min | PDF §4.1 | What crosses the interface in each direction (table); each part built against the contract with a stand-in, then the adapter `monitor_link.py`; who did what. |
| 7 | **Live scenarios** | 8 min | screen | Section 3 below. |
| 8 | Retrospective | 2 min | PDF §4.2-4.3 | Three problems with their root cause, three changes. Root causes are missing agreements, not bugs: contract never received by Part A, an obligation written on one side only, low stock never in the live channel. |

If time is short, cut block 7 to E2E-01 and E2E-03 (one normal, one off-normal: enough for the bonus) and blocks 4-5 to the criterion and one MC/DC table each.

## 3. Live scenarios

Narrate each step on both sides: what the ADC does, then what the dashboard shows.

**E2E-01 - Dispense (normal, about 1 min).**
ADC: sign in as `nurse1`, **Dispense** page, *Validate and unlock*, *Close simulated drawer*, *Confirm actual quantity* (1).
Expect within one heartbeat (≤ 30 s): the dispense is in the Monitoring history once (1 box, `nurse1`, no patient name, D3-D-01) and the stock drops by 1 on the dashboard.
While waiting: "the dispense is sent only once completed (D3-D-06), with a transaction ID that makes a resend harmless."

**E2E-02 - Alarm (normal, about 1 min).**
ADC: sign in as `admin1`, **Faults** page, *Inject simulated fault* (DRAWER_UNLOCK, ERROR).
Expect: the alarm (`dispensing_failure`, ERROR) on the dashboard within 2 s, the ADC shown FAULT. Dashboard: *Acknowledge* → it leaves the list, with who and when. ADC: select the fault, *Simulate cause resolved*, *Clear selected fault* → the dashboard shows the ADC ONLINE again.

**E2E-03 - The ADC goes down (off-normal, about 3 min).**
Present it as "the cabinet crashes or loses power". Close the ADC window (the Monitoring System keeps running).
Expect on the dashboard: UNREACHABLE at 45 s (status labelled stale, with the time of the last contact), then OFFLINE at 75 s with exactly one communication loss alarm.
Restart the ADC with the same command as in section 1 (`python connected_gui.py --monitor http://localhost:3333 --port 8701 --label "ADC West 214" --floor 2`).
Expect: the ADC registers again with the **same `adcId`** (kept in `adc_identity.json`, D3-D-07) and is ONLINE again at its first heartbeat; the communication loss alarm is still waiting for an acknowledgement (acknowledge it to close the scenario).

What to say while waiting:
- "The Monitoring System detects the silence on its own clock: 45 s and 75 s are 1.5 and 2.5 heartbeat periods, so one lost heartbeat is tolerated (D-01)."
- **Say it before the TAs notice:** the stock on the dashboard goes back up after the restart. The ADC prototype keeps its stock in memory and restarts with its demonstration stock (PDF §1.3); the identity and the unacknowledged transactions are kept in a file.
- What this scenario does not show live, and how it is covered: if only the link drops while the ADC keeps running, the ADC keeps dispensing locally, keeps every unacknowledged transaction and sends it again identical when the link is back, and the Monitoring System records it once (contract §7, SR-MON-02). This was run end to end on Nov 13 and Nov 17 (`integration-test-scenarios.md`) and is tested on each side by T-ADC-23/25/43/46 and T-MON-05/15/F02.

Do not close the ADC in the middle of a withdrawal: the drawer state of the prototype is in memory too.

**E2E-04 - Maintenance command (if time is left, about 1 min).**
Dashboard: ADC page, *Enter maintenance mode*, then *Leave maintenance mode*.
Expect: "delivered" shown; the ADC window changes at once; the dashboard shows MAINTENANCE, then ONLINE; both sendings in the audit log.

## 4. Fallback if the live integration fails

The base grade does not depend on the integration; only the bonus does. Do not debug in front of the TAs for more than a minute.

1. Say what happened and what it would mean (use the "what if" answers below).
2. Show the Monitoring System with its simulator, which plays the ADC side of the same contract:
   ```sh
   cd monitoring
   node ace adc:demo
   ```
   It resets the database, plays two ADCs and runs the D2 scenario step by step (Enter, or Next in the demo banner), including the communication loss.
3. Show the ADC side against its fake Monitoring System:
   ```sh
   cd adc
   python -m unittest -v test_monitor_link
   ```
4. Point to the joint runs of Nov 13 and Nov 17 (12/12 checks), recorded in `integration-test-scenarios.md`.

## 5. Questions at the boundary

Short answers; each names where the decision is written.

| Question | Answer |
| --- | --- |
| The other part changes the message format tomorrow: what breaks? | Only `monitor_link.py` on the ADC and the ADC Communication Manager (`protocol.ts`) on the Monitoring side know the format; the rest does not change. The Monitoring System rejects an unknown message with `400 INVALID_MESSAGE`, so the ADC keeps its transactions. The contract is versioned (v1.0, Appendix A): a change is a new version agreed by both parts, then E2E-01 to E2E-04 are run again. |
| What if I pull the cable now? | The ADC keeps working and keeps its transactions; the dashboard shows it UNREACHABLE at 45 s, OFFLINE at 75 s with one communication loss alarm (what E2E-03 just showed with the ADC down); on reconnection everything arrives once, thanks to the transaction ID. Run end to end on Nov 13 and Nov 17. |
| Why 45 s and 75 s? | 1.5 and 2.5 heartbeat periods of 30 s: one lost heartbeat is tolerated before any alert (Part B D-01). |
| Why a 10 s timeout for commands? | FR-COM-06 and the contract §4: no answer within 10 s is reported "failed", with no automatic retry; the user decides (D-04). |
| The Monitoring System shows a dispense the ADC has no trace of. Who is wrong? | Compare both sides by transaction ID: each ADC record has one UUID kept in `adc_identity.json` (D3-D-07), and the Monitoring System stores each ID once. A dispense with no ADC record would point to a wrong mapping; the audit log of both sides shows who sent what and when. |
| The acknowledgement is lost on the network: is the dispense counted twice? | No: the ADC sends it again identical, and the Monitoring System acknowledges an ID it already has without storing it again (SR-MON-02, T-MON-15, T-MON-F02). |
| Whose clock is used? | Timestamps are UTC with milliseconds (contract §2); the ADC clock is assumed synchronized with the hospital time server (D3-A-02). The 45/75 s silence is measured on the Monitoring clock, from the arrival of the last heartbeat. |
| Can the Monitoring System unlock a drawer? | No: left out on purpose (D3-D-02). The only command is `set_maintenance_mode`, refused with `409` during a fault or a withdrawal (D3-D-09). |
| What changes to add a second cabinet? | Nothing in the code: each ADC registers with its own `adcId`; a second ADC on the same machine needs another `--port` and `--identity`. |
| Who applies a command on the ADC when nobody is logged in? | A system account, `monitoring-system`, with Level 3 rights, recorded in the ADC audit log and unusable to log in (D3-D-08). |
