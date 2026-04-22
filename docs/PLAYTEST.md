# Playtest Plan — Penelope Game

For Hozy room and browser-3D review sessions, run [`review-session-checklist.md`](/home/p/PenelopeGame/docs/review-session-checklist.md) before using this broader playtest plan. Visual acceptance is invalid unless the active `assetRev` and layout version are confirmed in-browser.

## Purpose

Catch usability issues, balance problems, and crashes before release. Every
tester should run through Scenario A first, then pick at least one additional
scenario.

---

## Scenario A — First-time player (10 min)

1. Launch the game. Observe the main menu.
2. Click **Play**. Expect: home scene loads, Penelope visible, currency = 100,
   mood bar ~75%.
3. Click **Pet** three times. Expect: mood bar increases each time; after the
   third pet, the "Pet Penelope 3 times" mission auto-completes and +50 coins
   appears.
4. Click **Upgrade (50)** once. Expect: Cottage goes to Lvl 2; 50 coins
   deducted; if build mission requirements are met it also completes.
5. Click **Patch Game**. Play the minigame for 30 seconds. Expect: tears
   spawn, clicking patches them, timer counts down, results panel shows earned
   coins.
6. Click **Back to Home**. Confirm coins were added.
7. Click **Match Game**. Flip cards to find all 6 pairs. Expect: matched cards
   stay revealed, results show moves and coins earned.
8. Click **Back to Home**. Open **Missions** panel — confirm completed missions
   are removed and any remaining missions display correctly.
9. Click **Menu** button. Expect: returns to main menu; game was auto-saved.
10. Click **Play** again. Expect: state restored (currency, mood, building
    level, mission progress intact).

**Pass criteria**: no crashes, all UI readable, currency math correct,
save/load preserves state.

---

## Scenario B — Returning player (5 min)

1. Close and relaunch the game entirely.
2. Click **Play**. Expect: saved state loads (same currency, mood, building
   level from previous session).
3. Mood should have been saved and resumes decaying from the saved value (not
   reset to 75).
4. Play one minigame. Confirm rewards apply on top of saved currency.

**Pass criteria**: persistence works across process restarts.

---

## Scenario C — Broke player (5 min)

1. Spend all currency (upgrade building repeatedly until funds are
   insufficient).
2. Attempt an upgrade with 0 coins. Expect: nothing happens, no crash, no
   negative balance.
3. Play a minigame to earn currency. Confirm you can now upgrade again.

**Pass criteria**: no negative currency, graceful handling of insufficient
funds.

---

## Scenario D — Mission edge cases (5 min)

1. Complete all three starter missions. Open missions panel. Expect: "All
   missions complete!" message.
2. Close and reopen missions panel. Confirm it still shows the completed state.
3. Save, quit, reload — missions should remain completed.

---

## Scenario E — Settings (3 min)

1. From main menu, click **Settings**.
2. Drag volume slider. Confirm audio volume changes (once SFX are present).
3. Toggle fullscreen. Confirm window mode changes.
4. Close settings, start game, return to menu — settings should persist for
   the session.

---

## Bug report template

```
**Summary**: [one-line description]
**Scenario**: [A / B / C / D / E]
**Steps**: [exact reproduction steps]
**Expected**: [what should happen]
**Actual**: [what happened instead]
**Severity**: [blocker / major / minor / cosmetic]
```

## Balance notes to watch

- Is 100 starting coins enough to feel rewarding but not trivially easy?
- Does mood decay fast enough to create urgency without being punishing?
- Are minigame payouts balanced relative to upgrade costs?
- Is the Match Pairs efficiency bonus meaningful (fewer moves = more coins)?

Record observations and tweak constants in `game_state.gd` accordingly.
