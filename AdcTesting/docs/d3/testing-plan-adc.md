# 3. Testing Plan - ADC

The ADC is tested independently of the Monitoring System. Test oracles are Part A D2 `precise-specification.md` §3 function tables, `safety-critical-specifications.md` §§2–6 invariants, `traceability.md`, the five D3 safety requirements in [hazard-analysis-adc.md](hazard-analysis-adc.md), [D3 decisions](assumptions-and-decisions.md) and the agreed [interface contract](../part-b/interface-adc-monitoring.md). The six separately supplied Part A D2 documents describe an earlier prototype; the newer repository snapshot (cf832bf063125393ee8a3cd88515616985f900eb) adds staged dispensing, audit-first writes, GUI and an HTTP link. D3-D-02 excludes remote unlock from the integrated protocol; D3-D-03 assigns network low-stock reporting to Monitoring. Test oracles retain D2 required behavior except where an explicit D3 decision refines it. Selected function-table rows and legal boundaries are exercised; exhaustive verification is not claimed.

## 3.1 Test criterion - ADC

We target branch coverage for safety-related decisions and MC/DC on implemented compound dispensing interlock and quantity guards, because each condition must independently prevent unsafe access (F-ADC-02/03); statement coverage is used for data movement/display and simulated hardware is driven by test doubles.

| Module | Criterion | Justification (hazard) |
| --- | --- | --- |
| `access_control.py` | Branch | F-ADC-02: role or medication-permission errors can allow diversion. |
| `authentication.py` | Branch | F-ADC-05: failed login, account-specific lockout and recovery; F-ADC-02: valid credentials. |
| `dispensing.py` | Branch + MC/DC on pending/open interlock and requested-quantity guard | F-ADC-01/02/03: wrong drawer, unauthorized access or incorrect stock. |
| `inventory.py` | Branch + boundary | F-ADC-01/03: duplicate locations, wrong or negative stock. |
| `fault_manager.py` | Branch | F-ADC-04: failure to inhibit access or unsafe recovery. |
| `event_logger.py` | Statement + branch on capacity | F-ADC-06: audit overflow or refusal without warning. |
| `monitor_link.py` | Branch + HTTP stub + virtual clock | F-ADC-06: unsent warning; contract §7: lost acknowledgements and retries. |
| `monitor_communication.py` | Branch + stub | Legacy simulated transport; local buffering and remote-command checks (F-ADC-02/06). |
| `hardware_interface.py` | Statement + branch on simulated feedback | F-ADC-01/04: verify unlock/close failure paths without hardware. |
| `data_store.py` | Statement | In-memory storage and credential utilities; errors affect F-ADC-01/02. |
| `adc_app.py` | Branch on session expiry; statement otherwise | F-ADC-02/03: expired sessions or incomplete withdrawal. |
| `adc_gui.py` | Branch on session expiry/recovery; statement on display | F-ADC-02/06: session controls and warning display. |
| `models.py` | Statement | Data models; not independent safety decisions. |

### MC/DC test design

The implemented guard in `DispensingController.start_dispense()` is `self._pending is not None or self.hardware.is_open()`. The lecture override-key example is not the implemented dispense authorization; no override key is assumed. Let P = a withdrawal is pending, O = a drawer is open; reject when P OR O.

| Test | P | O | Reject |
| --- | --- | --- | --- |
| T-ADC-01 | F | F | F |
| T-ADC-09 | T | F | T |
| T-ADC-10 | F | T | T |

P independently changes the result in 01/09 (O false); O independently changes the result in 01/10 (P false). These three executed cases demonstrate MC/DC for this guard. T-ADC-01 also serves as the allow baseline for the requested-quantity guard in `start_dispense()`:

`not isinstance(quantity, int) or quantity <= 0 or quantity > med.quantity`

Let N = non-integer input, Z = non-positive quantity, E = exceeds stock. All four tests use the same initial stock (10), available medication, active nurse, Normal mode, free audit capacity, no pending dispense and closed drawer.

| Test | Quantity | N | Z | E | Quantity guard rejects |
| --- | ---: | --- | --- | --- | --- |
| T-ADC-01 | 1 | F | F | F | F |
| T-ADC-36 | 1.5 | T | F | F | T |
| T-ADC-37 | 0 | F | T | F | T |
| T-ADC-38 | 11 | F | F | T | T |

Independence pairs: N = 01/36; Z = 01/37; E = 01/38. Predicate values refer to the supplied inputs; Python short-circuiting need not evaluate the remaining predicates after a true term. The 1.5 input is explicitly an out-of-domain defensive API test, not a legal D2 quantity boundary; integer 0/1 and 10/11 are the relevant stock/quantity boundaries (T-ADC-04–06, 37–38). T-ADC-05 tests equality to recorded stock. All four quantity-guard tests passed. The later permission/policy gates are not claimed to be exercised by an over-stock request that is rejected earlier.

The complete D2 `safeDispense` guard (SPEC-DISP-01) is a conjunction of eleven conditions, not one implemented Boolean expression. The following matrix records selected requirement-level evidence with other practical preconditions safe; it is not a claim of full MC/DC for the abstract decision.

| D2 condition | Evidence | Scope |
| --- | --- | --- |
| Active local session | 01, 03, 19, 29 | Missing user rejected; retained user after expiry fails the required controller-level check; GUI expiry cleanup passes. |
| Medication permission | 01, 07, 18 | Denial verified; rejection audit missing. |
| Medication available | 01, 39 | Unavailable stock denied. |
| Quantity positive and within stock | 01, 04–06, 37–38 | Integer boundaries and selected MC/DC pairs. |
| Policy allows | 08, 34 | Excess denied and logged; repeat confirmation required. |
| Normal mode / no blocking fault | 01, 15, 16, 35, 40 | Mode and blocking fault are coupled in normal operation; no independent MC/DC claim for the two. |
| Known safe location | 01, 02, 10, 32, 33 | Known mapping and hardware simulation; not proof of physical sensor/wiring safety. |
| Audit writable | 01, 28 | Full audit log prevents access. |
| Request not completed | 01, 17 | Duplicate completed request denied. |

MC/DC is demonstrated for two implemented guards only. The failed stale-session test prevents claiming conformance to the complete authorization decision. No override-key behavior is invented from the lecture example.

### Coverage achieved

Executed on Linux with Python and coverage.py 7.13.3 using Xvfb for Tkinter. **89 tests ran: 86 passed, 3 failed, 0 skipped.** The full suite includes 50 pre-existing tests and 39 added tests. Failed tests contribute executed paths to coverage but do not establish conformance.

Overall: 1240/1725 statements (71.9%); 247/444 branch arcs (55.6%); combined coverage 68.6%. The combined figure includes unlaunched entry points and interactive UI code.

| Module | Statements | Branch arcs | Principal uncovered paths / reason |
| --- | ---: | ---: | --- |
| `access_control.py` | 13/14 (92.9%) | 8/8 (100.0%) | All measured branch arcs exercised; one uncalled log-view statement. |
| `authentication.py` | 38/46 (82.6%) | 13/20 (65.0%) | Direct clear-lockout authorization, configuration and password-change edge cases not fully exercised. |
| `dispensing.py` | 118/130 (90.8%) | 40/48 (83.3%) | Malformed request IDs, missing-medication policy lookup, pending ownership/no pending, stock or mode changes at completion, and legacy wrapper invalid-confirmation branch not fully exercised. |
| `inventory.py` | 65/79 (82.3%) | 14/22 (63.6%) | Invalid registration quantities, full containers, unknown policy, invalid correction amounts, policy assignment and missing records not fully exercised. |
| `fault_manager.py` | 49/55 (89.1%) | 15/22 (68.2%) | Missing/inactive fault IDs, another blocking fault remaining, maintenance already active/fault and exit authorization paths not fully exercised. |
| `event_logger.py` | 41/59 (69.5%) | 15/30 (50.0%) | Pruning acknowledged records at capacity, fault-log overflow, acknowledgement lookup and privileged clear paths not fully exercised. |
| `monitor_link.py` | 219/242 (90.5%) | 60/78 (76.9%) | Registration/acknowledgement edge cases, status text, stop path and malformed/duplicate command/configuration cases not fully exercised; virtual scheduler now exercised. |
| `monitor_communication.py` | 66/76 (86.8%) | 14/22 (63.6%) | Legacy simulated outbox loops, duplicate/invalid remote commands and other rejection paths not fully exercised. |
| `hardware_interface.py` | 14/14 (100.0%) | 6/6 (100.0%) | All measured branch arcs exercised in simulated hardware. |
| `data_store.py` | 29/32 (90.6%) | 6/6 (100.0%) | All measured branch arcs exercised; malformed hash and password utility statements not all exercised. |
| `adc_app.py` | 51/186 (27.4%) | 2/70 (2.9%) | GUI and module drivers used; most interactive CLI menu and input branches not exercised. |
| `adc_gui.py` | 476/688 (69.2%) | 54/104 (51.9%) | GUI driver exercises selected pages, session expiry and audit warning display; other dialogs, timer and navigation branches remain. |
| `models.py` | 61/61 (100.0%) | N/A | No branch arcs measured. |

Exact missing lines and branch arcs are retained in `evidence/adc-final-coverage.txt` and `evidence/adc-coverage.json` in the contribution package. The entry-point scripts (`main.py`, `gui_main.py`, `connected_gui.py`) were not launched and have zero coverage. Coverage.py measures statements and branch arcs; the independence tables above establish MC/DC separately. Neither the aggregate nor individual coverage figures certify safety.

## 3.2 Unit test cases - ADC

Each module-level test uses an isolated fresh ADC fixture with real local dependencies or simulated hardware; tests 23–27 and 43–46 are boundary/intra-part communication tests and tests 29 and 47 are GUI integration checks, listed here for traceability. `test_d3_adc.py` names new tests by ID. Existing tests are mapped below. Tests use synthetic demo medication/accounts, not real clinical data.

| ID | Test case (inputs) | Expected result | Traces to | Observed result | Pass/Fail |
| --- | --- | --- | --- | --- | --- |
| T-ADC-01 | Active nurse session; MED-001 stock 10; request 1; no pending dispense; drawer closed | Unlock only Container 1 once; no stock change yet | SR-ADC-01/02; INV-DISP-2; SPEC-DISP-01 r1; FR-DISP-04 | Container 1 unlocked once; stock 10 | Pass |
| T-ADC-02 | Level 2; register second medication at occupied Container 1 | Reject; no duplicate container record | SR-ADC-01; INV-INV-2; SPEC-INV-01 r2; FR-INV-03 | ValueError; two original records retained | Pass |
| T-ADC-03 | No authenticated user; stock 10; request 1 | Reject; no unlock or stock change | SR-ADC-02; INV-AUTH-1; SPEC-AUTH-02 r1; SPEC-DISP-01 r2 | PermissionError; no unlock; stock 10 | Pass |
| T-ADC-04 | Active nurse; stock 0; request 1 | Reject; no unlock or stock change | SR-ADC-02; INV-DISP-1; SPEC-DISP-01 r2; FR-DISP-02/03 | ValueError; stock 0; no unlock | Pass |
| T-ADC-05 | Active nurse; stock 1; request 1; close; confirm 1 | Allow; final stock 0 | SR-ADC-02/03; INV-DISP-1/5; SPEC-DISP-02 r1; SPEC-INV-02 r1 | Stock 0 after confirmation | Pass |
| T-ADC-06 | Active nurse; stock 1; request 2 | Reject; no unlock; stock remains 1 | SR-ADC-02; INV-DISP-1; SPEC-DISP-01 r2; FR-DISP-02/03 | ValueError; stock 1; no unlock | Pass |
| T-ADC-07 | Active Level 1 nurse; medication permission 1; stock 10; request 2 | Reject; no unlock or stock change | SR-ADC-02; INV-DISP-1; SPEC-AUTH-02 r2; SPEC-DISP-01 r2 | PermissionError; no unlock; stock 10 | Pass |
| T-ADC-08 | Active nurse; policy allowance 1; stock 10; request 2 | Reject; no unlock; audit rejection | SR-ADC-02; INV-DISP-1/7; SPEC-DISP-03 r1; FR-DISP-08 | PermissionError; DISPENSE_REJECTED recorded | Pass |
| T-ADC-09 | Precondition: first dispense pending after drawer closed; second request | Reject second request; no second unlock | SR-ADC-02/03; INV-DISP-1/5; SPEC-DISP-01 r2; SPEC-DISP-04 r3 | PermissionError; no second unlock | Pass |
| T-ADC-10 | Precondition: no pending dispense; another drawer is open; request 1 | Reject; no additional unlock | SR-ADC-02/03; INV-DISP-1/5; SPEC-DISP-01 r2; known-safe-location guard | PermissionError; no unlock | Pass |
| T-ADC-11 | Request 2; confirm 1 before close, then close and confirm 1 | Reject early confirmation; stock 10 until closure; then 9 | SR-ADC-03; INV-DISP-5; SPEC-DISP-02 r1/2; FR-DISP-06 | PermissionError then stock 9 | Pass |
| T-ADC-12 | Request 2; drawer closed; confirm 3 | Reject; stock remains 10 | SR-ADC-03; INV-DISP-5; SPEC-DISP-02 r2; FR-DISP-06 | ValueError; stock 10 | Pass |
| T-ADC-13 | Start withdrawal; cancel without quantity confirmation; L2 corrects stock to 9 | Mark unavailable, stock unchanged until correction; then available at 9 | SR-ADC-03; INV-DISP-6; INV-INV-5; SPEC-DISP-02 r2; SPEC-INV-02 r2/3 | Unavailable at 10; available after correction to 9 | Pass |
| T-ADC-14 | Start withdrawal; simulated close sensor failure | Fault mode; unavailable medication; stock unchanged | SR-ADC-03/04; INV-DISP-6; SPEC-DISP-02 r3; SPEC-FAULT-01 r2 | RuntimeError; Fault; unavailable; stock 10 | Pass |
| T-ADC-15 | Raise Error; attempt dispense; L2 tries clear before repair, then after repair | Fault within 3 s; block unlock and premature clear; return Normal after repair and clear | SR-ADC-04; INV-FAULT-1–4; SPEC-FAULT-01 r2; SPEC-FAULT-02 r1/2 | Fault within 3 s of raise call; both denials; Normal after clear | Pass |
| T-ADC-16 | Raise Critical; resolve condition; L2 then L3 clear | Reject L2; permit L3; Normal if no blocking fault | SR-ADC-04; INV-FAULT-1–4; SPEC-FAULT-02 r3/4 | L2 PermissionError; L3 clears; Normal | Pass |
| T-ADC-17 | Complete request; repeat same request ID | Reject duplicate; no further unlock or stock reduction | FR-DISP-05; SPEC-DISP-04 r1; INV-ID-1/2 | ValueError; no unlock; stock 9 | Pass |
| T-ADC-18 | Active nurse; medication permission 1; request 2; audit space available | Deny unlock AND record rejection | SR-ADC-02; SPEC-DISP-01 r2; FR-LOG-02 | Denied; audit count remained 1 (no rejection event) | Fail |
| T-ADC-19 | Previously authenticated nurse; session expired at 76 s; direct controller call with retained user object | Reject expired session at unlock boundary; no unlock | SR-ADC-02; INV-AUTH-1; SPEC-AUTH-02 r1; SPEC-AUTH-03 r3; INV-AUTH-2 | Current session cleared but controller accepted retained user; no PermissionError | Fail |
| T-ADC-20 | Three failed logins for nurse1; correct nurse password; correct admin password | Only nurse account blocked; admin login permitted | SR-ADC-05; INV-AUTH-4; D3-D-11; SPEC-AUTH-01 r1/3/4; FR-AUTH-06 | Nurse PermissionError; admin login succeeds | Pass |
| T-ADC-21 | Configure 1 s lockout; three failed attempts; wait 1.1 s; correct credentials | Account can log in after duration | SR-ADC-05; INV-AUTH-4; D3-D-11; SPEC-AUTH-01 r2; FR-AUTH-06 | Nurse login succeeds | Pass |
| T-ADC-22 | Audit capacity 20; append 17 then 18 records; append another | No warning at 85%; one Warning at 90%; mode Normal; no duplicate warning | SR-ADC-05; D3-D-12; SPEC-LOG-02 r1; FR-LOG-09/12 | No warning at 17; exactly one at 18; Normal; still one | Pass |
| T-ADC-23 | Pending completed transaction; fake HTTP server delays response beyond shortened test timeout; next cycle answers 200 | Keep transaction after timeout; retry next cycle with identical payload; stop resending only after ack | Interface contract §7, §3.2; FR-COM-09; SPEC-COM-02 r1–4; INV-ID-4 | One heartbeat in failed cycle; error and unacknowledged record; identical resend; acknowledged after 200 | Pass |
| T-ADC-24 | Audit capacity 20; reach 90%; fake Monitoring 200 | Warning sent as hardware_fault; Normal mode | SR-ADC-05; D3-D-12; D3-D-04; SPEC-COM-01 | One warning alarm sent; Normal | Pass |
| T-ADC-25 | Completed dispense; fake registration 200 and heartbeat 500; next cycle 200 | Retain and resend same transaction payload; clear error after success | Interface contract §7, §3.2; FR-COM-09; SPEC-COM-02 r1–4; INV-ID-4 | Identical transactions in consecutive cycles; error cleared | Pass |
| T-ADC-26 | Previously registered ADC; next heartbeat 404 ADC_NOT_REGISTERED | Re-register automatically then resend heartbeat | Interface contract §7, §3.1; FR-COM-02; SPEC-COM-01; registration per contract | Heartbeat → register → heartbeat | Pass |
| T-ADC-27 | Completed withdrawal of 2; fake server acknowledges received; next cycle | Send one completed transaction with correct fields; no resend after ack | Interface contract §3.2; D3-D-06; FR-DISP-06; SPEC-DISP-02 r1; SPEC-COM-02 r3; INV-ID-4 | One transaction with quantity 2; next heartbeat empty | Pass |
| T-ADC-28 | Audit capacity exhausted; valid request with stock available | Reject before physical unlock | SR-ADC-02; INV-DISP-1; SPEC-LOG-01 r2; INV-INV-7 | RuntimeError; no open drawer; stock unchanged | Pass |
| T-ADC-29 | GUI active session; pending withdrawal; session expires | Cancel and quarantine pending stock; end session | SR-ADC-02/03; INV-AUTH-1; INV-DISP-6; SPEC-AUTH-03 r3/4; SPEC-INV-02 r2 | GUI session cleared; pending removed; medication unavailable | Pass |
| T-ADC-30 | Level 2; stock 19; replenish 1 | Stock 20; matching audit entry | FR-INV-05/11; SPEC-INV-01 r3; INV-INV-3/5 | Stock 20; REPLENISHMENT event records 20 | Pass |
| T-ADC-31 | Level 2; stock 19; replenish 2 | Reject entire addition; stock 19 | FR-INV-11; SPEC-INV-01 r4; INV-INV-3 | ValueError; stock 19 | Pass |
| T-ADC-32 | Active nurse; unknown medication ID; request 1 | Reject; no unlock or stock change | SR-ADC-01; SPEC-DISP-01 r2 | ValueError; no unlock; original stock 10 | Pass |
| T-ADC-33 | Valid request; actuator simulated unlock failure | No completion; no stock change; Fault mode | SR-ADC-04; SPEC-DISP-02 r3; SPEC-FAULT-01 r2 | RuntimeError; Fault; no completed ID; stock 10 | Pass |
| T-ADC-34 | Prior confirmed withdrawal 1; repeat request within policy, first without then with repeat confirmation | No unlock until intentional repeat confirmed; then pending access | FR-DISP-10; SPEC-DISP-03 r3/4 | First PermissionError; no unlock; after confirmation Container 1 unlocked once | Pass |
| T-ADC-35 | Warning fault only; otherwise valid request | Remain Normal; allow safe dispense access | FR-FAULT-06; SPEC-FAULT-01 r1; INV-FAULT-6 | Mode Normal; Container 1 unlocked | Pass |
| T-ADC-36 | Active nurse; stock 10; non-integer request 1.5 (defensive input) | Reject; no unlock or stock change | SR-ADC-02; SPEC-DISP-01 r2; §2.2 integer quantity domain | ValueError; no unlock; stock 10 | Pass |
| T-ADC-37 | Active nurse; stock 10; request 0 | Reject; no unlock or stock change | SR-ADC-02; SPEC-DISP-01 r2; INV-DISP-1 | ValueError; no unlock; stock 10 | Pass |
| T-ADC-38 | Active nurse; stock 10; request 11 | Reject; no unlock or stock change | SR-ADC-02; SPEC-DISP-01 r2; INV-DISP-1 | ValueError; no unlock; stock 10 | Pass |
| T-ADC-39 | Level 2 marks medication unavailable; active nurse requests 1 | Reject; no unlock or stock change | SR-ADC-02/03; SPEC-DISP-01 r2; SPEC-INV-02 r2; INV-DISP-4; INV-INV-4 | ValueError; no unlock; stock 10 | Pass |
| T-ADC-40 | Cabinet in Maintenance; active nurse requests 1 | Reject normal dispense; no unlock or stock change | SR-ADC-02; SPEC-MODE-01 r3; INV-DISP-3 | PermissionError; no unlock; stock 10 | Pass |
| T-ADC-41 | Request 1; close drawer; confirm actual quantity 0 | Stock unchanged; completed local record states confirmed zero | SR-ADC-03; SPEC-DISP-02 r1; SPEC-INV-02 r1; INV-DISP-5; D3-D-06 | Stock 10; DISPENSE_COMPLETED, confirmed 0 | Pass |
| T-ADC-42 | Request 1; close drawer; confirm −1 (invalid input) | Reject; no completion or stock change | SR-ADC-03; SPEC-DISP-02 r2; INV-DISP-5 | ValueError; stock 10; no completed ID | Pass |
| T-ADC-43 | Virtual clock; pending transaction; registration 200, heartbeat 503 then 200; no state changes | Retry at next 30 s cycle with identical payload and acknowledge | Contract §7 (5xx); SPEC-COM-02 r1–4; INV-ID-4 | Cycles at 0 and 30 s; one identical transaction; acknowledged | Pass |
| T-ADC-44 | Virtual clock; heartbeat 503; new Warning at 5 s | New alarm triggers next scheduler iteration before regular retry; next normal cycle 30 s later | Contract §7 (new alarm), §4.1; SPEC-COM-02 r4; D3-D-04 | Cycles at 0, 5, 35 s; alarm sent and not resent after acknowledgement | Pass |
| T-ADC-45 | Virtual clock; model each synchronous response taking 10 s; one worker | No second cycle before response; resume periodic dispatch after completion | Contract §7 (at most one in flight); SPEC-COM-01 | Cycles begin at 0, 40, 80 s; three requests; no overlap in single-worker model | Pass |
| T-ADC-46 | Completed transaction; heartbeat 503; reconstruct entire ADC application with same identity file; next heartbeat 200 | Register same adcId; resend identical unacknowledged transaction | Contract §7 (ADC restarts); §3.1; D3-D-07; INV-ID-4 | Same adcId; transaction list empty after reconstruction instead of containing one pending transaction | Fail |
| T-ADC-47 | GUI nurse session; reduced audit capacity 20; reach 18 entries; navigate to Faults | Display Warning with audit-capacity description; mode Normal | SR-ADC-05; D3-D-12; F-ADC-06; FR-LOG-09 | One AUDIT_LOG_NEARLY_FULL row, WARNING severity and archive message; Normal | Pass |

Row references (`r1`, `r2`, etc.) count data rows in the named D2 function table, excluding its header. Where a case tests only part of a row (e.g., T-ADC-34 does not verify the displayed reset time), the observed result is limited to the asserted behavior; Pass does not certify every postcondition of that specification. Cases 30/31 use legal integer additions on either side of the resulting capacity boundary (20/21). Cases 36 and 42 deliberately inject invalid inputs; they are not legal domain boundary tests. T-ADC-47 verifies display on the Faults page, not an automatic banner on every screen. D3-D-11 refines the earlier lockout recovery wording and D3-D-12 adds the 90% warning.

### Test implementation mapping

- T-ADC-01–19, 23–24, 30–47: `adc/test_d3_adc.py` (methods named by ID).
- T-ADC-20–22: `adc/test_safety_regressions.py` (`test_failed_logins_lock_only_that_account`, `test_lockout_ends_after_its_duration`, `test_audit_log_warns_once_at_90_percent_without_blocking`).
- T-ADC-25–27: `adc/test_monitor_link.py` (`test_unacknowledged_transaction_is_sent_again_identical`, `test_registers_again_on_404_then_sends_heartbeat`, `test_completed_dispense_is_sent_once_with_all_fields`).
- T-ADC-28: `adc/test_safety_regressions.py` (`test_full_log_prevents_hardware_unlock`).
- T-ADC-29: `adc/test_gui_integration.py` (`test_session_expiry_cancels_pending_and_quarantines`).

All other existing tests also ran; the table is a traced selection, not a claim that 47 rows equal the 89 individual methods.

### Open failures and limits

- **T-ADC-18:** `AccessControl.require_medication()` raises on a denied permission; `start_dispense()` does not catch and audit that exception. SR-ADC-02 requires a rejection record. Keep denial and add an auditable rejection path when log capacity permits.
- **T-ADC-19:** the application clears `current_user` on expiry, but the controller accepts a retained `User` object without a session check. The normal GUI expiry workflow passed T-ADC-29; the direct call is a defense-in-depth gap, not evidence that a logged-out GUI user can dispense. Enforce current session validity at the controller boundary or agree and enforce an explicit trusted-caller contract.
- **T-ADC-46:** after a failed heartbeat, a freshly constructed ADC with the persisted identity file registers with the same `adcId`, but its volatile EventLogger has lost the pending transaction. Contract §7 explicitly requires retained transactions after restart; the optional D1 inventory-restart features do not waive this agreed interface behavior. Persist pending transaction payloads and acknowledgement state atomically with stable IDs, or obtain an explicit team-approved contract revision.
- T-ADC-15 measures reaction from software fault injection, not physical sensor detection latency. T-ADC-22/24 use reduced test capacity; the production limit is 500. T-ADC-23 shortens the HTTP timeout for deterministic execution; constants 10 s / 30 s are checked. T-ADC-43–45 execute the real scheduling loop under virtual monotonic time, including a new alarm and simulated response delay; they verify single-worker scheduling, not OS timing or arbitrary concurrent external calls. T-ADC-46 confirms the restart retention gap. T-ADC-47 verifies screen content when the user opens Faults; live refresh on every page and production-scale log capacity are not exhaustively verified. No live Monitoring System, physical cabinet or production safety certification is claimed.

## 3.3 Integration testing within the ADC

Use bottom-up integration according to Part A D2 `modular-decomposition.md` §3: start with DataStore, EventLogger, AccessControl and HardwareInterface; integrate Authentication and FaultManager next, then InventoryManager, DispensingController, Monitoring Communication Manager and finally Local UI. The newer ADC adds InventoryManager → FaultManager/HardwareInterface dependencies, GUI composition and `MonitorLink` alongside the legacy `MonitorCommunication`; drive the real local modules with unittest and Tkinter drivers, simulated drawer feedback, patched time/timeout where applicable, and replace the external Monitoring System with `FakeMonitoring` (`test_monitor_link.py`) returning 200 acknowledgements, 404 ADC_NOT_REGISTERED, 500 or timeout to exercise contract §7 retention, next-cycle resend, re-registration, virtual-clock scheduling and restart retention. T-ADC-46 fails restart retention; T-ADC-47 drives the GUI Faults page to check the audit warning.

The near-full audit callback is wired at the application composition root, so the combined EventLogger/FaultManager warning behavior is tested there rather than asserting a new independent cyclic USES hierarchy. This follows the supplied D2 design while accounting for D3 code changes. No live Part B instance is needed.

### Reproduction

From the repository root, enter `adc/` and run:

```sh
python -m unittest -v test_d3_adc
python -m coverage run --branch --source=. -m unittest discover -v
python -m coverage report --omit="test_*,*test*" -m
python -m coverage json --omit="test_*,*test*" -o adc-coverage.json
```

On Linux use `xvfb-run -a` before the coverage run; Windows/macOS use a graphical desktop for Tkinter. Install coverage.py if needed (`python -m pip install coverage`). The expected exit code of the current full suite is 1 because of the three reported failures (89 executed, 86 passed); do not suppress them. A failing test is acceptable for the handout when reported honestly. For the team PDF, retain the six-column format and include the core unit and boundary tests, the failure findings, and the intra-part paragraph; the complete table and raw evidence remain in the repository contribution. A Part B review and rerun against the latest repository revision are still required.
