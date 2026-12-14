# Escapement spec: independent horology check

Date: 12 Dec 2026. Checked: `escapement-spec.json` and `escapement-spec.md` (not edited). Method: re-read the primary texts myself (Playtner 1910, Gutenberg 21978; Keystone 1904, Gutenberg 17021; Wikipedia "Lever escapement" raw text; the ETA 2824-2 technical PDF; the Witschi testing manual PDF; the Rolex US 8,529,122 text; the Horopedia Swiss lever page) and recomputed every derived number in Python. Nothing rendered, queued or published; no RunPod time used.

## Verdict: FIX FIRST (small fixes, then ok to animate)

The mechanism physics is sound. The order of events, the 15-tooth wheel, the 24 deg pitch, the 12 deg step, the beat maths, the lift time and the left/right and clockwise conventions all check out. There are four problems that would make the film wrong or unreadable, and all four are fixes to the spec text and shot list, not a redo:

1. The balance rim and hairspring sit over the pallet corners and the impulse jewel, so the hero macro (H5) and Short pictures V09-V11 would not show the contact (E1).
2. The order of contacts inside the impulse is reversed (E2).
3. The lever keyframes use a fixed 3.70 ratio that does not match the spec's own centre distances (E3).
4. The fourth wheel is placed at the movement centre, which the cited ETA sources do not support (E4).

## Confirmed (re-derived, no change needed)

| Claim | My check |
|---|---|
| 15 club teeth, 24 deg pitch, wheel steps 12 deg (half a tooth) per beat | Playtner: "15 teeth ... 360 / 15 = 24 deg"; Wikipedia: "exactly one half of the 24-degree angle". 15 teeth x 2 beats = 30 beats per turn. |
| 28,800 vph = 8 beats/s = 4 Hz; beat 125 ms; 691,200 beats/day | 28,800/3600 = 8; 86,400 x 8 = 691,200. |
| Escape wheel 16 rpm; fourth wheel 1 rpm; ratio 16:1; 112/7 | 8 beats/s / 30 = 0.2667 rev/s = 16 rpm. Ratio fixed by rate, so 112:7 (or 96:6) is right. Fourth wheel moves 12/16 = 0.75 deg per beat: correct. |
| Sequence: rest/lock, unlock (with slight wheel recoil), impulse, jewel leaves, drop, lock, draw/run to banking, free swing | Wikipedia and Horopedia agree (Horopedia: rest, unlocking, impulse, safety = jewel loses contact, then wheel and lever travel "for nothing"). Spec order matches. |
| Lock / run / total lock definitions | Playtner: lock = depth "at the moment the drop has occurred"; run = motion to bankings after the drop; total lock = lock + run. The spec's unlock through 2.0 deg then 0.5 deg run after the drop is consistent. 14.0 = 2.0 + 11.5 + 0.5 adds up. |
| Recoil on unlock 0.2 deg | Lever moves 2.0 deg x 1.4 mm = 0.049 mm; x tan 12.5 deg = 0.0108 mm; / 2.425 mm = 0.255 deg. Matches Horopedia 0.15-0.25 deg. |
| Which jewel does what | Entry pallet = where teeth enter the pallet span; with the wheel clockwise and the wheel below the pallet arbor, that is the left one (corner at 120 deg from the wheel centre; teeth pass it before the 60 deg one). Stem against the left banking pin with the entry stone deep in the wheel: lever angle +7 is counter-clockwise, the stem moves left. Impulse jewel: balance counter-clockwise moves the jewel right, lever clockwise, wheel clockwise. All consistent with Wikipedia (left banking pin, anticlockwise balance unlocks). Pallet stones lock and take impulse; roller jewel flicks the fork; guard pin and safety roller only guard. |
| Drop is the loudest sound | Witschi: "third and loudest sound ... drops onto the locking face". |
| Lift time 6.64 ms at 300 deg / 50 deg; 7.38 ms at 270; 6.42 ms at 310; 5.3% of a beat | Witschi A = lambda / (2 sin(pi f t)); my values: 6.64 / 7.38 / 6.42 (50 deg) and 6.77 / 7.53 / 6.55 (51 deg). "About seven thousandths of a second" is fair. |
| Lift angle 50 deg (ETA) / about 51 deg (Witschi); amplitude 270-310 deg | Both quoted correctly. Rolex patent also gives lift:lever "typically 3.6:1" and a 275 deg control movement. |
| Hairspring stiffness 6.32e-7 N m/rad; inertia 10 mg cm2 = 10e-10 kg m2 | I (2 pi f)^2 = 10e-10 x 631.7 = 6.32e-7. Rim mass check gives about 9.8 mg cm2. Spiral length 141 mm and k = E t3 h / (12 L) = 6.2e-7: consistent. |
| Locking circle 4.85 mm, arm 1.40 mm, stone width 0.25-0.28 mm, tooth arc 1.0 mm | 2.8 cos 30 = 2.425 mm radius; 2.8 sin 30 = 1.40 mm; 6 deg at 2.425 mm = 0.254 mm; 24 deg at 2.5 mm = 1.05 mm. |
| Escape wheel locked about 95% of the beat; contact 5.3%; balance free about 95% | 0.985 + 5.654 + 0.5 + 0.2 = 7.34 ms of 125 ms = 5.9% moving; fine. |
| Short script: 97 words; hook 7 words; turn at word 32-41 | Counted line by line: 97. |
| Escape wheel and fourth wheel directions as seen from the back | Fourth wheel counter-clockwise from the back = clockwise from the dial, as a seconds hand. Escape wheel opposite. Correct. |
| Spec quotes from S10, S11, S03, S04, S19 | Checked against the text: Playtner (1.5 lock, 0.25 run, 10 deg drop to drop, 10.25 bank to bank, 12 deg draw, 28 deg impulse angle, 4 7/8 pin, 4/7 safety roller), Keystone, Witschi, Wikipedia and Rolex all say what the spec says they say. |

## Errors and doubtful claims

Severity: A = wrong on screen or wrong fact, fix before animating. B = fix or decide before the final render. C = nit.

### E1 (A) The balance hides the contact the film is about
Spec positions: balance centre (-3.57, 6.356), rim outer radius 4.75 mm, rim width 0.40 mm (so the rim runs from r = 4.35 to 4.75 mm) at z 1.50-2.00. The two pallet locking corners are at (-4.782, 2.10) and (-2.358, 2.10). Their distance from the balance axis is sqrt(1.212^2 + 4.256^2) = 4.425 mm, which is inside the rim band. So, seen from +z (the bridge side, which every camera uses), the balance rim runs straight over both locking corners, the exact tooth-on-stone contact that H5 and Short pictures V09-V13 are supposed to show. The impulse jewel at (-3.57, 5.60) is 0.756 mm from the balance axis, directly under the hub, the two arms and 13 coils of hairspring (z 2.2-2.35, radius 0.45-3.0). H4 says the parts "descend back into place", and H5 does not hide the balance or the hairspring ("balance rim cutting the top edge"). The spec only notes the 0.9 mm rim overlap with the escape wheel, not these.
Fix: in H4/H5 and V09-V13 hide the hairspring and ghost or hide the balance (arms and rim) and keep the roller, jewel and fork. A real open watch also hides the jewel from the back. State this in the shot list ("balance and hairspring hidden in the macro, one frame shows the balance returning") and in the disclaimer. Check the same for H1: with plain bridges on, the lever and wheel are hidden, so H1 is a hero of the outside only.

### E2 (A) Order of contacts inside the impulse is reversed
Spec section 4, impulse row: "the tooth tip slides across the entry stone's impulse face, then the stone's corner slides along the tooth's own impulse plane (club tooth)". Horopedia (the spec's own S12 page, which I re-read) describes the opposite: the impulse starts when the resting tip (locking corner) of the pallet stone meets the impulse plane of the tooth, and ends when the impulse tip of the tooth reaches the impulse tip of the stone. Playtner's own split (3 deg of the lever on the teeth, then the remaining 5.5 deg on the pallets) fits that order. For a club tooth the pallet corner climbs the tooth's ramp first and the tooth tip then slides along the stone's face. The spec's S10/S11 quotes do not state the order, so the spec's order is unsupported. The macro in H5 would show it for 5.65 s on screen.
Fix: reverse the order in the impulse row, in the JSON, and in the V10 picture description (pallet corner on tooth ramp, then tooth tip on stone face).

### E3 (A/B) Lever keyframes do not match the spec's own geometry
The spec drives the lever with a fixed ratio: psi = 7 - (theta + 25) / 3.7037, so 50 deg of balance gives 13.5 deg of lever. But with its own numbers (arbor to balance centre 3.556 mm, jewel radius 0.756 mm, fork acting length 2.8 mm) the exact lever angle for a jewel at theta from the line of centres is atan(r sin(theta) / (C - r cos(theta))). I computed: at 10 deg 2.67 deg (ratio 3.74), at 17.6 deg 4.61 deg (3.82), at 25 deg 6.35 deg (3.94). So 3.70 is only the value at the centre, and the true travel across the 50 deg is 12.7 deg, not 13.5. The jewel is rigid on the balance and the lever is keyed, so the jewel would drift off the slot side by roughly 0.8 deg x 2.8 mm = 0.04 mm (about 10 px at the 240 px/mm macro), visible as the jewel floating off or biting into the fork. Also Horopedia says the pin and fork lose contact briefly between the end of unlocking and the start of impulse ("the fork catches up with the impulse pin"); the spec holds contact the whole way.
Fix: do not key psi from theta. Compute the lever angle from the jewel's position and the slot side each frame (the slot is wider than the jewel, so contact is on one side), and take the lever angles in the table as outputs. If the 14 deg bank-to-bank stays, the 3.57 ratio in the table (50/14) is the right summary; the 3.70 is the centre value only.

### E4 (B) Fourth wheel at the movement centre is not supported by the sources
Spec section 2 puts the fourth wheel at (0, 0) "central seconds (S02)". S02 says only "hours, minutes, central second". The ETA parts list (S01) shows both a "Second wheel" and an "Intermediate wheel, assembled", which is how a central-seconds movement is built: the fourth wheel (called the second wheel by ETA) is off-centre and the central seconds hand is driven through the intermediate wheel. The spec's real-movement claim is therefore wrong, even if the generic layout works for the drawing. The 3.57 mm escape wheel position is also derived from the invented module 0.06, so the whole layout is an estimate.
Fix: change the wording to "generic layout; the fourth wheel is shown on the plate axis for simplicity, not as in the 2824". Or move it off-centre. Do not claim the ETA layout.

### E5 (B) 14 deg lever with a 10.5 deg wheel step: the spec borrows two incompatible books
S10 and S11 are both built on a 10-10.25 deg lever, with 8.5 deg of lever for impulse and 10.5 deg of wheel action. The spec keeps the 10.5 deg wheel travel, takes 14 deg from Horopedia and Rolex, and sets the impulse at 11.5 deg of lever. That is possible with steeper impulse faces (my estimate: about 32 deg against about 25 deg in Playtner, from 0.281 mm of stone travel against 0.444 mm of tooth travel) but the 5.0 / 6.5 deg tooth/stone split has no source. Horopedia's 12-20 deg range does cover 14 deg, and 3.6:1 with a 50 deg lift gives 13.9 deg, so the lever angle is defensible; the faces and the split are not sourced.
Fix: keep 14 deg, but label the impulse-face angles and the tooth/stone split "derived, not sourced", and draw the faces from the geometry (wheel step vs stone travel) rather than copying Playtner's profile. Never show those angles on screen.

### E6 (B) The draw angle has no reference line
Spec says "locking face set at the draw angle (model 12.5 deg)". Wikipedia says "to the radial". Playtner measures the 12 deg from the line from the pallet centre to the locking corner (his lines EB/FB), and says the entry face leans toward the wheel centre, the exit face away. The two readings differ by 30 deg of layout. A modeller who takes "the radial" will cut the faces wrong, and the draw would then push the lever off the banking pin.
Fix: state "12.5 deg measured from the line through the locking corner perpendicular to the wheel radius (Playtner)" and verify with the recoil check above (0.25 deg).

### E7 (B) Short narration: "Two ruby jewels on a fork lock it"
The two pallet stones sit on the pallet arms of the lever; the fork is the other end, with the slot. Calling the whole part the "pallet fork" is normal watch usage, but "on a fork" is loose in a script that goes to non-watchmakers, and the picture V04 (stones flash orange) does not show a fork. Suggested: "Two ruby jewels on a lever lock it."

### E8 (B) Hook length
7 words at 165-170 wpm is 2.5 s (the spec says so itself). The bible's 2 s hook budget is missed by about half a second; the number does land by 1.4 s. Decide: shorten ("Eight times a second, it stops." = 6 words) or accept.

### E9 (B) Numbers on labels that are examples, not ETA facts
Label 05 "Ø ~ 9.5 mm" comes from a Rolex patent's conventional example (S20), not from ETA; label 02 "Ø ~ 5 mm" from one Seiko Epson embodiment (S21). The "every number on a label is sourced" claim is true, but the sources describe other movements. With a "MODEL" tag this is acceptable; do not describe them as ETA figures. Label 06 says "12-15 turns" (from a metal-spring patent) while the model draws 13: fine.

### E10 (C) Smaller points
- The model hairspring is drawn flat with its stud at 3.0 mm and no regulator index. Real 2824-type movements have an index with curb pins; a horologist will notice its absence on the balance bridge but it is not part of the escapement. Mention "regulator omitted" in the notes.
- Row "Drop" says the tooth lands on the exit stone "1.5 deg deep": the drop (wheel angle) and the lock (lever angle) are both 1.5 in the model but are different quantities. Say "locks, lock 1.5 deg of lever".
- Witschi's wording for the third sound includes "the escape wheel strikes the banking pin" (it means the lever). Do not copy it into foley notes.
- Drop (0.5 ms) and run (0.2 ms) durations are estimates, labelled as such. At 1/1000 they show for 0.5 s and 0.2 s on screen; the phase strip will flicker through DROP and LOCK. Hold DROP and LOCK on the phase strip for at least 0.5 s each, or say it is stretched.
- Horopedia's table was machine-translated: "unlocking (drop angle)" is a translation artefact and should not be used as a term.
- 112-tooth fourth wheel at module 0.06 gives a 0.19 mm pitch; ETA's real tooth counts were not found. The spec already says this is an estimate and gives the 96/6 fallback; I agree with 96/6 if the wide shots look soft.

## Does the shot list show anything physically wrong?

- H1: ok as an outside view. At 1/8 speed balance peak is 39 deg per frame (7,540 / 8 / 24): fine. No escapement is visible under plain bridges (see E1).
- H2: explode order and offsets are coaxial where they should be (hairspring, balance, roller share x/y offset): fine.
- H3: 150 deg at 10 deg/s over 15 s: correct arithmetic; every label is in frame at least 4 s: correct.
- H5: timings are exactly the model (6.64 ms plus 0.5 plus 0.2 = 7.34 s at 1/1000): correct. Problems: E1 (hidden contact), E2 (order), E3 (jewel/slot fit). The "SPEED 1/1000" and "t from unlock, 0 to 7.3 ms" counter are honest.
- Short V01: eight 12 deg steps a second at 24 fps is one step every third frame: arithmetically right; the aliasing note (12 deg is half the 24 deg pitch) is a real risk and the orange-tooth fix is the right one.
- Short V14: a 125 ms bar with a 7 ms sliver is to scale (5.6%).

## What the pilot should do next

1. Apply E1-E4 to the spec (a short edit, not a rewrite) and hide the balance and hairspring in H5 and V09-V13.
2. Build the lever motion from geometry (E3), not from keyframes.
3. Then ok to animate H5 and the Short first (they carry the look test), H1-H3 after.

## Sources used for this check

- Playtner, An Analysis of the Lever Escapement, 1910 (Gutenberg 21978): lock/run/total lock definitions; 10 / 10.25 deg; 1.5 deg drop; draw 12 deg from the lines EB/FB; 28 deg impulse angle; pin 4 7/8 deg; 4/7 safety roller; 3:1 to 5:1 impulse ratios.
- Keystone, Watch and Clock Escapements, 1904 (Gutenberg 17021): 10.5 deg wheel action, club-tooth division of impulse.
- Wikipedia, Lever escapement (raw text): left banking pin, anticlockwise balance unlocks, drop, half of 24 deg, draw 11-15 deg.
- Horopedia, Swiss lever escapement: phases, impulse start/end contacts, free travel of the balance between unlocking and impulse, total lift 12-20 deg.
- ETA 2824-2 technical communication (parts list: Escape wheel, Intermediate wheel, Third wheel, Second wheel).
- Witschi, Testing methods for mechanical watches (2025): lift 51 deg, 270-310 deg, formula A = lambda / (2 sin(pi f t)), three sounds.
- Rolex US 8,529,122: "typically 3.6:1", control movement 275 deg.
- My own Python for lift times, recoil, hairspring stiffness, lever geometry and balance-rim position.

Not verified: patent dimensions S21, S22, S24-S26 and the supplier listings S27-S28 (taken as quoted). Ranfft, Caliber Corner and the Cousins catalogue were not used.
