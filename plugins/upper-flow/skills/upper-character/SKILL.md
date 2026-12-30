---
name: upper-character
description: Model and rig a character in Blender so that it still looks right in poses that are not in the clip - people, animals on two legs, creatures, mascots, with face, hands, clothes, gear, skeleton, weights and a short performance. Use for 캐릭터 모델링, 리깅, rig, armature, skinning, weights, walk cycle, or when a character tears, stretches or its clothes do not follow.
---

# Character and rig

For a film with multiple performers, use [cast](cast.md) in place of the solo portrait workflow below. It includes a short armature and grounded walk API and the per-actor test.

The largest difference between good and bad characters was **which bones each part may follow**, then parts in the wrong place, then the face.

Lengths are for a height of 1.8. Front is -Y, up +Z, +X is the character's left (`.L`). Use C for the absolute path to [this skill’s scripts](scripts) and keep the work folder current. Helpers include `C/rigkit.py` (`bind`, `cloth_over_legs`, `front_open`, `aim_bone`) and `C/hands.py` (`make_hand`, `grip`, `replace_hand`).

Time, as shares of the limit: skeleton and head by 20%, body, clothes, hands and a first rig test by 50%, corrections by 65%, then motion and render. Plan and finish as in `upper-plan` and `upper-finish`.

## 0. Head first

Build skeleton, head, eyes, mouth, hair and hat before the body, bind them to `head`, save, run `<blender-python> C/rigkit.py model.blend face.png` and open the picture. All four views: two eyes with irises, a mouth, nothing crossing an eye. Correct it before going on. Positions in the face are head centre plus offset, never the offset alone: that left eyes at the feet. Hair ends at the hairline, the brim above the eyes. More in part 3.

## 1. Skeleton and body

1. One table of joint positions; bones and surfaces both read it. hips > spine > chest > neck > head; shoulder > upper_arm > forearm > hand; thigh > shin > foot; no finger bones yet, 5 to 8 for a tail, 2 for a scarf or long cloak.
2. Rest pose: arms 35 to 45 degrees away from the body, legs apart. Lower the arms with keys.
3. Torso from 10 to 18 cross-sections. **Each arm is one tube from shoulder to wrist, each leg one tube from hip to ankle**, 20 to 28 points around, at least 5 rings within 0.05 of each elbow and knee. Never cut a limb at the joint: that made feet and forearms float.
4. Legs and trousers exist under robes too, down into the boots. Neighbouring parts overlap by 0.02.
5. Proportions follow the request. Unless realism is asked for, keep the head large and the face round (about as wide as high): a person 4 to 5 heads tall, an animal 3, cute 2.5 to 3, SD or toy 2 to 2.5.

## 2. Weights: list the bones for every part

Never automatic weights, never a search over all bones. `bind(ob, rig, [allowed bones])`; one name means rigid.

| Part | Allowed bones |
|---|---|
| torso, shirt body, vest | hips, spine, chest; never upper_arm |
| arm, sleeve | upper_arm, forearm, hand of that side |
| trousers | hips, thigh, shin of that side; split the pelvis at x = 0 |
| boot | shaft: shin alone, ending below the knee; foot part: foot. The leg inside it gets shin alone from the boot's top edge down |
| head, hair, hat, eyes | head |
| backpack, straps / belt, pouches | chest / hips |
| long cloak | chest, then its own cloak bones; never arm bones |
| short shoulder cape | chest; outer edge up to 0.55 upper_arm of that side |

6. A sleeve is its own tube that starts 0.03 inside the torso and runs past the elbow to the cuff. Do not merge sleeves and torso into one mesh.
7. **Robe, coat, skirt**: trousers inside from the waist into the boots, 0.05 between cloth and thigh, open at the front about half a radian to each side of -Y; `front_open(rig, [coat])` must return `front`. Bind it like the torso. Then, once, after every other `bind`: `cloth_over_legs(rig, [coat, lining, hem, pockets, buttons, seams], [trousers_L, trousers_R])`. First list: the cloth and everything sewn on it, not the vest or shirt. No skirt bones: with keys alone they stay still in every other pose.
8. Buttons, trim, seams, laces, straps take their position from the cloth surface, raised by 0.002 to 0.01, and the same bones as that cloth.

## 3. Face and hands

9. The front of the head is one function y = face(x, z); nose, cheeks, sockets, chin or muzzle are bumps in it. Eyes, lids, brows and lips are thin patches 0.001 to 0.003 in front of it. No ball eyes, no stick mouth. Look from 45 degrees on both sides.
10. **Do not model hands yourself, call `C/hands.py`** after arms and sleeves exist, once per side: `make_hand(rig, 'L', size=S, mat=skin)`; `style='cute', fingers=3` or `4`; `glove=True` with leather or steel as `mat` (leave it out if the arm already has a cuff). S is wrist to middle knuckle, about 0.05 of the height, more for cute. It makes the mesh, the finger bones and the weights: do not bind or remesh it. Mittens only if the request asks for them. An animal gets `pads=pink`. Fur or cloth relief on a hand stays below 0.003, more looks like plaster and hides the fingers.
11. **Something held**: build the prop with a straight round handle, all parts around its own origin, then `grip(rig, 'R', [handle, guard, blade])`, **the held part first**. It closes the hand in the **rest pose** and ties the prop to the hand bone. A grip that lives only in keys opens in every other pose, and a prop on an empty stays behind. Then turn wrist or arm until the prop points where you want.
12. A free hand stays slightly open; curl single fingers with keys around their local X.

## 4. Rig test before motion. Never skip

13. Save, then `<blender-python> C/rigkit.py model.blend rigtest`. Run it right after the first bind, not at the end. It bends the body, checks the hands and names every fault with its remedy. Correct hands, NOT CARRIED, LOOSE and DETACHED first, then POKE, then TORN.
14. POKE counts more than TORN. "Nothing torn" is no pass: weaker weights remove TORN and push the legs through the coat. Lines that may stay: tight layers overlapping by the same number in every pose, a leg swinging back into a long cape. Write such a line in `defects.md` as `- [k] POKE in stride: because ...`.
15. Open `hands.png` and `rigtest.png` and enlarge them for what the lines miss. A fault in one part is in every part built the same way. Correct all, **test again**. 18 of 26 recorded characters were delivered with faults their maker had read, most with the reason "not seen in the clip": the rig is used in other poses. `done.py check` does not pass while the test is missing, older than the file or still names faults. A further pass on an existing character starts with this test.

## 5. Performance

16. Pose with `aim_bone`, parents first. Set two rotations on one bone by multiplying; assigning the second erases the first.
17. An action has a small counter-move before it (4 to 5 frames), a peak that is held or repeated, and a settling end. The lead comes from the elbow; wrist and fingers follow 2 to 3 frames later. The whole body takes part: chest 6 to 8 degrees, head 10 to 14, the other arm 5 to 10, two blinks and one change of expression.
18. Walk: planted feet stay fixed in the world. Ears, tail tip and cloth follow 2 to 4 frames late.
19. The figure fills at least 60% of the picture height, head, hands and feet stay in it, the held thing stays clear of the face, and the camera does not move away at the peak.
20. Render numbered frames, resumable (`final.py`). Reopen the saved file at the end: one armature, all named bones, no point without weight.
