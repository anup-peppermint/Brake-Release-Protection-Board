# External battery brake harness (ZL Tech traction)

> **Date:** 2026-11-27
> **Objective:** Where the ZL Tech brake harness is documented, and what the firmware does with it.
> **Document:** [External_Battery_Harness.pdf](External_Battery_Harness.pdf) (rev C) — schematic,
> wiring diagram, wire list, firmware checks, review notes and open items.

## Summary (rev C)

- **Manual push mode switch S1:** one latching, lit IDEC switch, 2 NO contacts + lamp.
  - **S1a (3–4):** releases both brakes through D3 / D4 (UF5408, one per brake), so each drive
    MOSFET only carries its own coil's current.
  - **S1b (13–14):** switches BRAKE_24V to PUSH_24V, which feeds the lamp and V6 input X3 in
    parallel. The lamp is on only in manual push mode.
- **V6 inputs (J8):** X3 push mode, X4 left brake feedback, X5 right brake feedback.
- **Push mode needs no e-stop:** the switch frees the brakes in hardware, and the firmware
  turns the drives off once the robot has stopped.

## Firmware (Traction, `apps/robot_logic/modules/traction/`)

- **Push mode** (X3, `zl_tech_hub_motor/brake_release_input`):
  - switch on: the robot stops under motor torque, never coasting at speed;
  - then the drives turn off once both wheels are under *Push Mode Stop Speed* for *Push Mode
    Stop Time*;
  - they stay off while the switch is on, also after an e-stop release, and come back on when
    it is off.
- **Brake feedback** (X4 / X5, compared with the drive's brake command and X3; table on page 4
  of the PDF):
  - LOW while held, after the wheel ran 0.5 m free: the drive brake output or the push switch is
    shorted — an alarm, and the robot drives on;
  - HIGH after a release: the brake did not release — no speed until it reads LOW; counted like
    an overcurrent;
  - HIGH while held with push on: S1a, D3 / D4 open — an alarm.
- **Overcurrent limit** (every traction drive): each overcurrent stops the robot, and the drives
  come back after 2 s. The 10th within 10 m on one motor turns traction off until restart. A
  blown F1 or a broken brake wire shows this way, as the wheel drives into a clamped brake.
- **Settings, under Traction Motor:**
  - Left / Right Brake Feedback Input (X4 / X5 for this harness; NONE = no check);
  - Push Mode Stop Speed / Time;
  - Drive Fault Retries / Distance (10, 10 m).
- **Seen on Skateboard View:**
  - the traction tab's summary;
  - the Crash logs page's Traction errors, kept in the board's flash and stamped with UTC once
    the board has the time.
  - On the Modbus navlink later.
