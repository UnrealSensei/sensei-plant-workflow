# Checks

What to check, when, and how. A phase isn't done while one of its checks hasn't run; **a check that checked nothing
fails** (zero vertices, zero frames). Record the evidence in the plant's `renders/` and `log.md`, not in prose alone.

| Check | When | How | Passes when |
| --- | --- | --- | --- |
| **Image look** | Phase 2, every image | Open it | One whole leaf (or the sheet's cuttings apart), plain background, even light, right species and season |
| **Cut-out** | Phase 3 | `cutout.py` writes `<name>_check.jpg` (over magenta) and the element count | No background at the edges, no holes, the expected element count |
| **No baked shading** | Phase 3 | The albedo next to a lit render of the same leaf | The albedo has no shadow, highlight or AO; the lit leaf looks lit, not double-shaded |
| **Leaf variety** | Phase 3–4 | A sheet of the plant's leaf images | Several clearly different leaves; a marked leaf used once |
| **Shoot in Blender** | Phase 4 | Close-up and side view | Leaves curled and angled, stalks reading as stalks, leaves attached at their petioles |
| **Lit colour** | Phase 5, 6 | Mean colour of the lit crown in a render vs the texture and the target | Close; a grey-blue crown under the sky means specular too high, not wrong colour |
| **Shoot in Unreal** | Phase 5 | Close-up at rest, then two frames a couple of seconds apart | Looks right lit; moves; stays attached. **User review** |
| **Silhouette** | Phase 6 | From the plant's camera vs the target | Outline, gaps, density and leaf size match; close-up and low angle show no hidden flaws |
| **Islands** | Phase 6, 7 | Count loose parts in Blender | One island per leaf (or blade, petal); none merged by a weld or a join |
| **Wind data** | Phase 7 | `pivot_pack.verify()`, or the colour script's report, or a probe | Masks exact, decode error < 0.001 cm, UV0 and colours unchanged, pinned vertices stationary |
| **Export** | Phase 7 | Re-import the FBX in Blender, decode again | Same triangle count, same UV channels, wind data decodes |
| **Shader compiled** | Phase 8 | A frame of the plant | Not the default checkerboard, not world grid |
| **Nanite** | Phase 8 | Mesh settings | On (or off by setting), Preserve Area, ≤ 4 UVs |
| **Bounds** | Phase 8 | Largest offset measured on the mesh vs max WPO displacement and bounds scale | The bound covers the motion with a margin |
| **Wind running** | Phase 8–10 | Two frames of the same view a couple of seconds apart | Pixels change on the plants and not on the ground (a showcase row of flowers changed 13 % of the pixels below the horizon; a row of trees 6 %) |
| **Wind right** | Phase 9–10 | Probes: sample vertices at fixed times | Roots and pinned vertices stay put; leaves stay on their twigs; heads keep their shape; potted stems clear the rim through the cycle |
| **Balance** | Phase 9 | Same-time frozen frames, and motion split into common and local parts | Less broad sway than local motion (⚙ `wind_balance: local`) |
| **Scene untouched** | Every capture | Post-process volumes' `export_text()` before and after; user-moved actors skipped | Identical; nothing the user changed was written |
| **Saved** | End of every task | Blender file saved; Unreal dirty packages saved | Nothing left unsaved |

**Close-up and low angle.** Matching from the plant's camera isn't the whole check: before calling a phase done, also
look close up and from about 30 cm off the ground, where flaws the main view hides show up (stems missing under
heads, leaves floating off twigs, alpha fringes).
