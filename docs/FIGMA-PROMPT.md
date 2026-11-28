Design and prototype the COMPLETE mobile product "ReComp": every screen, component, state and flow described below, from first launch to daily use. This prompt is your only brief. Do not ask questions, leave placeholders, use lorem ipsum or add features that are not listed. If you cannot finish in one response, stop at the end of a section, say which sections remain, and continue in order without changing the style.

====================================================================
1. PRODUCT
====================================================================
ReComp is a personal food-logging PWA (installable web app) for ONE user in Malaysia who is aiming for body recomposition. It answers one question: "Does what I eat on gym days and rest days match my targets?"

- About 3 varied meals a day, often local or mixed dishes. Rough estimates are acceptable. The user owns a food scale and is more precise when there is time.
- Logging methods: reuse a saved food, describe the meal in text, take or choose a photo, or type the values by hand.
- AI only drafts items. The user always reviews and confirms before anything is saved.
- Online only. One user, so no profiles, social features, subscriptions, ads or admin.
- There is NO sign-in, sign-up, account or avatar screen.
- Not included: barcode scan, weekly summary, meal plans, AI coaching or chat, streaks, badges, offline logging, import or restore, dark mode.
- English UI. Dates like "Sat 28 Nov 2026". Times in 24-hour format. Malaysia time.
- "Values" below means calories (kcal), protein (g), carbs (g) and fat (g).

====================================================================
2. DELIVERABLE
====================================================================
A. A style page: colour variables, text styles, spacing, radius, shadows and icons.
B. A component library with all variants and states.
C. All screens and all their states, each labelled with the IDs below (S1, S2 and so on).
D. A clickable prototype covering all flows in section 7. If you build with code, keep data in local mock state so adding, editing, removing and toggling really update every total. Add a small "Demo states" panel, outside the phone frame, to trigger loading, load error, save failure, offline, AI failure and daily limit.
E. A flow map page showing how screens connect.

Frame 390x844, one column. Must also work at 320 wide and with 200% text. On wider screens, centre a column no wider than 448.

====================================================================
3. VISUAL STYLE
====================================================================
Playful, clean "soft neo-brutalism". The reference is one button: white rounded rectangle, thick dark navy outline, a solid lavender shadow offset down and to the right with NO blur, and a centred navy extra-bold italic label. Apply this language to the whole product with plenty of white space. Friendly and confident, not childish.
Never use gradients, glass effects, blurred shadows, photos as decoration or dark mode.

COLOUR VARIABLES
navy          #1D1A4A  text, outlines, icons
lavender      #B8B3FF  offset shadows, selected states, progress fill, highlights
white         #FFFFFF  app background, cards, inputs
lavender-tint #F1F0FF  section backgrounds, skeletons, progress tracks
navy-muted    #45426A  secondary text, hints, disabled controls
success       #166534  confirmed results only
warning       #854D0E  cautions only
danger        #B42318  errors and destructive actions only
Rules: never put lavender text on white. Navy text on lavender is allowed. Status colours always come with an icon AND words. No other colours.

TYPOGRAPHY: Nunito. Italic only on titles, headings and buttons.
Screen title   28/34 ExtraBold Italic
Section head   20/26 ExtraBold Italic
Button label   18/24 ExtraBold Italic
Big number     32/38 ExtraBold, tabular figures
Card title     17/24 ExtraBold
Body, input    16/24 Regular or SemiBold
Hint, nav      14/20 Regular or Bold

SPACE AND SHAPE
8pt grid. Screen side padding 16. Gap between sections 24, between related elements 8 or 12.
Radius: 16 buttons and inputs, 20 cards and dialogs, full for pills.
Outline: 3 navy on buttons and key cards; 2 navy on inputs, list cards and secondary buttons.
Shadow: x6 y6 blur 0 lavender on primary buttons and key cards; x4 y4 on small controls. None on inputs, long forms or list cards.
Leave room so shadows are never clipped.
Icons: rounded line icons, 2 stroke, navy, 24.

APP ICON AND SPLASH
Wordmark "ReComp" in navy ExtraBold Italic. App icon: a white rounded square with navy outline, lavender offset shadow and a navy italic "R". Splash: icon centred on white. Also make a maskable icon with safe padding.

====================================================================
4. COMPONENTS (auto layout, variants)
====================================================================
C1 Button, 56 high.
 - Primary: white fill, 3 navy outline, lavender offset shadow, navy label. It must look like the reference.
 - Secondary: white fill, 2 navy outline, no shadow.
 - Destructive: white fill, 2 danger outline, danger label and icon.
 - Text link: navy underlined, 44 high touch area.
 States: default; hover; pressed (button moves 4 right and down, shadow shrinks to 2); focus (3 navy ring, 3 gap); disabled (navy-muted, dashed outline, no shadow); busy (spinner plus "Saving…", same size).
C2 Segmented control "Rest | Gym". Selected: lavender fill, check icon, bold. States: default, focus, saving, failed.
C3 Text field, decimal field, select, radio group, textarea, date field. Visible label above, hint below. States: empty, filled, focus, read-only while saving, error (2 danger outline, icon, message under field).
C4 Calorie hero card: big "eaten" number, "of 2190 kcal", thick flat bar, and words "1153 kcal left", "x kcal over" or "On target".
C5 Macro progress card for Protein, Carbs, Fat: name, "51.7 / 126 g", flat bar, words "74.3 g left" / "x g over" / "On target". Bar: lavender fill, 2 navy outline, tint track. When over, the bar is full and shows an end marker plus the word "over". Over is information, not an error: do not use red.
C6 Meal card: time, meal totals "419 kcal · P 14.4 g · C 69.6 g · F 10.5 g", item rows (name, quantity, unit, values), "Edit" button.
C7 Draft item card: "Item 1" heading, fields Name, Quantity, Unit, Calories (kcal), Protein (g), Carbs (g), Fat (g), "Remove item 1". Numeric fields may sit in two columns, one column at 320. Variants: normal, flagged ("Check values", warning icon, "Calories don't match the macros."), error, AI-filled.
C8 Portion multiplier: minus button, slider, plus button, value such as "1.00×". Range 0.25 to 3, step 0.25, default 1.
C9 Method tabs: "Saved", "Text", "Photo".
C10 Saved food row: name, item count, totals, "Use" and "Edit".
C11 Bottom navigation: Today, Saved, History, Weight, Settings. Icon plus label. Active: lavender pill, bold label. Respect the safe area.
C12 Top bar with back link and screen title.
C13 Sticky alert banner, offline banner, inline error summary, inline success message, toast (never steals focus).
C14 Confirmation dialog.
C15 Empty state (simple navy line illustration with lavender accent, one sentence, one action).
C16 Loading skeleton: static lavender-tint blocks. Never show zeros while loading.
C17 Load error block: warning icon, message, "Retry".
C18 Targets table with Rest and Gym columns.
C19 Line chart with data table.

====================================================================
5. NAVIGATION MAP
====================================================================
Launch → Today (S2)
Bottom navigation: Today (S2), Saved (S8), History (S10), Weight (S11), Settings (S12)
Today → Add meal (S3) → Review (S6) → Today
Add meal: Saved tab (S3) → S6 | Text tab (S4) → analysing (S5) → S6 | Photo tab (S4b) → S5 → S6 | "Enter manually" → S6 blank
Today or History → Edit meal (S7) → back to where it came from
Saved (S8) → use food → S6 | Edit → Edit saved food (S9)
Settings (S12) → targets, export, install help
The bottom navigation stays visible. Add meal has no navigation tab; it is the main action on Today.

====================================================================
6. SCREENS AND STATES
====================================================================

S1 SPLASH AND INSTALL
- Splash with icon and wordmark.
- Install help (also reachable from Settings) with separate steps for iPhone (Safari: Share, then Add to Home Screen) and Android (browser menu, then Install app). A dismissible install card may appear on Today.
- "A new version is available" prompt with "Update" and "Later". Never reload without asking, so a draft is not lost.

S2 TODAY (home)
Top to bottom: small "ReComp" wordmark; title "Today"; date; "Day type" Rest | Gym control; primary "Add meal"; calorie hero card; three macro cards; "Meals" heading with meal cards in time order.
Keep "Add meal" visible without scrolling.
States:
 a. First use: no targets and no meals. Show "No targets yet." with "Set them in Settings", "No meals yet." and "Add meal". Show no progress bars. Logging still works.
 b. Targets set, no meals.
 c. Normal with 2 meals (default sample).
 d. One value over target.
 e. Protein target reached, with one small celebration.
 f. Loading skeleton.
 g. Load error: "Could not load." with Retry. No old or zero totals.
 h. Day type: "Saving…", then "✓ Saved". The selection and targets change only after the save succeeds.
 i. Day type failed: "Not saved. Still showing a rest day. Try again."
 j. After actions: "✓ Meal saved", "✓ Changes saved", "✓ Meal removed".
An untouched day is Rest by default.

S3 ADD MEAL, SAVED TAB (the first and default tab)
Title "Add meal", note "Not saved yet. It is saved with the time you press Save." Tabs. A search field and a name-ordered list of saved foods. Picking one opens S6 prefilled. Every tab shows an "Enter manually" link.
Empty: "No saved foods yet. Save a meal from the review screen." with buttons to Text and manual entry.

S4 ADD MEAL, TEXT TAB
Textarea "Describe what you ate", example hint "1 plate nasi lemak with a fried egg", primary "Estimate".
Note: "The estimate is a draft. You check it before saving."
States: empty text error; text too long; exact saved-name match (ignoring capitals and extra spaces) shows an offer card "Use your saved food?" with "Use saved food" (no AI call). The user must confirm. Similar but not exact names are never substituted.

S4b ADD MEAL, PHOTO TAB
Two large actions: "Take photo" and "Choose photo". Then a preview with "Estimate" and "Change photo".
Notes: "The photo is sent to an AI service to estimate your meal. ReComp does not keep it. The AI service has its own retention rules." and "A photo cannot show weight, oil or sugar reliably."
States: unsupported file type, file too large, camera unavailable (offer choose a file or Text).

S5 ANALYSING AND AI FAILURES
 a. "Estimating your meal…" with a simple static status, no fake percentage, and "Cancel". Note: "Cancelling still counts as an AI call."
 b. Failed, timed out (30 seconds) or unreadable result: manual entry opens with the message "Could not estimate. Enter the meal yourself." The typed description stays visible. No automatic retry.
 c. Daily limit reached: "Daily AI limit reached. It resets at 00:00 Malaysia time." Buttons "Use a saved food" and "Enter manually".

S6 REVIEW AND MANUAL ENTRY (one shared screen)
Top to bottom: "Not saved yet" label; live "Draft total" with all four values; flagged items first; item cards (C7); "Add another item"; portion multiplier; primary "Save meal"; secondary "Save as reusable meal".
Rules:
- Totals recalculate instantly as the user types.
- 1 to 20 items. At 20, disable adding and show "An entry can have up to 20 items."
- Name is required, up to 100 characters. Quantity is above 0. Unit is required free text up to 20 characters, such as g, cup or piece. Values are 0 or more. Numbers allow up to 2 decimals. Use the decimal keypad.
- The multiplier scales every item's quantity and values from the opening values, not from the previous step.
- A flagged item (calories differ by more than 25% from 4×protein + 4×carbs + 9×fat) can still be saved. Show no confidence score.
- In a new draft the last item cannot be removed.
Variants: prefilled from a saved food; prefilled by AI; blank manual entry; manual entry after AI failure.
States: saving (fields read-only, button busy); validation ("Not saved. Check the marked fields." with focus on the first error); save failed or unconfirmed ("Not saved." all input kept, "Save meal" to try again, "Discard changes", note "Discarding does not undo a save that already reached the app."); success returns to Today with "✓ Meal saved".
"Save as reusable meal": dialog asking for a name, with success and "A saved food with this name already exists." Saving a reusable meal does not by itself log it.

S7 EDIT MEAL
Back link to the previous screen, title "Edit meal", time, note "Changes are not saved until you press Save changes. Leaving this screen discards them, unless a save is running or has failed." Same item form with "Save changes". "Remove meal" separated at the bottom. No multiplier on this screen.
Quantity scaling: changing only a saved item's quantity scales its calories and macros. Typing a calorie or macro value stops this for that item. Hint: "Changing the quantity scales the calories and macros. Typing one of them stops this." If the unit changes: "The unit is different, so the calories and macros are as saved. Check them."
Confirmation: "Remove this meal?" / "It leaves Today and its totals. The record is kept, but the app cannot bring it back." Buttons "Yes, remove meal" (destructive) and "Keep meal". Busy: "Removing…". Failure: "Could not confirm the removal. Try again; removing it twice is harmless."
Removing the only item: "A meal needs at least one item. You can remove the whole meal."
Other states: loading, load error, "This meal was removed or does not exist."
Editing a logged meal never changes a saved food.

S8 SAVED FOODS
Title "Saved", search, name-ordered rows (C10). "Use" opens S6 to log today. "Edit" opens S9. No delete or archive.
States: loading, load error, empty "Save a meal from review.", no search results.

S9 EDIT SAVED FOOD
Name field and item cards, "Save changes". Note "This does not change meals you already logged." States: duplicate name, invalid field, last item cannot be removed, saving, save failed, saved.

S10 HISTORY
Title "History", date selector with previous and next day arrows and a calendar. Future dates disabled. For the chosen date: Rest | Gym control, calorie hero card, macro cards, meal cards with Edit, "Add meal to this day".
When adding to a past day, show that date clearly on S3 to S6 and ask for the meal time.
States: loading, load error, "No meals on this day.", "No target for this date." (before the first target: show eaten totals without bars), future date refused, day type saved or failed. No celebration on past-day changes.
Past days keep the targets that applied then.

S11 WEIGHT
Title "Weight". Entry card: Weight (kg), Date (today by default), "Save weight". Below: "7-day trend" line chart (navy line, lavender points with navy outline, labelled axes), latest average in large figures, then a table: Date, Reading, 7-day average. Explain: "Each point is the average of readings in the 7 days ending on that date. Missing days are ignored." Show gaps honestly. Tap a row to correct it.
One reading per date: choosing a used date says "This updates the reading for this date."
States: loading, load error, empty "No readings yet.", one reading only, weight must be above 0 and at most 500, future date refused, saving, failed, saved.

S12 SETTINGS (one scrolling screen, clear sections)
1. Notice box: "These are starting estimates, not medical advice. Not for anyone under 19, pregnant or breastfeeding, or with a current or past eating disorder. Ask a health professional if you have a medical condition or are underweight."
2. "Current targets": "Since <date>. * marks your override." Table with Rest and Gym columns and rows for the four values, then "Weekly average: 2070 kcal per day".
3. "Your inputs" in this order:
   Weight (kg)
   Height (cm)
   Age (years), 19 to 78
   Sex (used by the formula): Female, Male
   Daily activity, not counting training: Mostly sitting / Some walking / On your feet most of the day
   Training days per week, 0 to 7, hint "This changes the weekly average only."
   Minutes per session, including rests, hint "Enter 0 if you have no training days."
   Training intensity: Light / Moderate / Vigorous
   Fat loss per week, % of body weight: 0 (no deficit) / 0.25 (default) / 0.5 / 0.75
   Body fat % (optional)
4. "Overrides (optional)": "A value here replaces the calculated one. Leave it empty, or press Reset, to use the calculated value. Changes apply when you save." Four fields each for Rest day and Gym day, each with "Reset" and "Last calculated: x". These two groups may be collapsible.
5. "Save targets". Success "✓ Saved. These targets apply from today."
6. "Export your data": "One JSON file with your meals including removed ones, saved foods, target history, day types and weights. The file holds health data and is not encrypted, so keep it private. The app cannot import or restore it." Button "Prepare export"; then "Preparing…"; then "File ready: 12 meals, 31 items, 3 saved foods, 1 target set, 5 day types, 5 weights." with "Download file"; or "Could not prepare the export. No file was made." with "Retry".
7. "Install app" help (S1).
States: first use with empty form (fat loss preset to 0.25); loading; load error (export still available); field errors with nothing changed; saving; failed with input kept; calorie floor warning "The calculation reached its minimum calorie level, so your chosen fat-loss rate will not be met."; cannot calculate: "No target can be calculated from these inputs. Fill in all eight overrides."
The app calculates targets without AI. In the prototype use the sample results below and do not invent a formula.

S13 GLOBAL STATES
- Offline banner: "You're offline. Nothing can be saved right now." Keep what is typed on screen, disable Save and Estimate, queue nothing.
- Back online: banner clears. The user presses Save again; never retry automatically.
- Unconfirmed save or removal while on another screen: sticky banner, for example "Not saved: your new meal. Review", "Not saved: your changes to the 13:05 meal. Review" or "Removal not confirmed: the 13:05 meal. Review". It stays until a retry succeeds or the user discards.
- A new-meal draft is kept when switching screens. Unsent edits to an existing meal are discarded on leaving. A reload loses everything unsaved.
- Opening the app with no connection is not supported; show only an offline notice, never old data.

====================================================================
7. END-TO-END FLOWS (all must be clickable)
====================================================================
F1  First run: splash → Today with no targets → Settings → fill inputs → Save targets → current targets appear → Today shows targets.
F2  Install: install card → iPhone or Android steps → launch from home screen.
F3  Gym day: Today → switch Rest to Gym → saving → saved → targets update from 1910 to 2190 kcal.
F4  Repeat meal (fastest path, under 15 seconds, 3 taps): Today → Add meal → pick saved food → Save meal → Today with updated totals.
F5  Text estimate: Add meal → Text → Estimate → analysing → review → fix a flagged item → Save meal → Today.
F6  Photo estimate: Add meal → Photo → take or choose → preview → analysing → review → adjust multiplier → Save meal.
F7  Manual: Add meal → Enter manually → two items → Save meal.
F8  AI failure: Text → analysing → failed → manual entry with text kept → save. Also the daily-limit path to a saved food.
F9  Save reusable: review → Save as reusable meal → name → duplicate error → new name → appears in Saved.
F10 Edit: Today → Edit → change quantity, values scale → Save changes → totals update.
F11 Remove: Edit → Remove meal → confirm → Today → totals update.
F12 Failed save: Save meal fails → input kept → go to Today → sticky banner → Review → retry → success.
F13 Protein goal: save the meal that first reaches the protein target → one celebration.
F14 History: pick yesterday → change day type → add or edit a meal → only that day changes.
F15 Weight: add reading → chart and table update → correct a reading → invalid value error.
F16 Targets override: set an override → asterisk appears → Reset → save → calculated value returns, past days unchanged.
F17 Export: Settings → Prepare export → ready → Download; also failure → Retry.
F18 Offline: lose connection on review → banner, Save disabled → reconnect → Save.

====================================================================
8. UX AND MOTION RULES
====================================================================
- Mobile first, one-handed. Main actions within thumb reach and never hidden behind the navigation or keyboard.
- Never say "saved" before the server confirms it. Never lose typed input after a failure.
- Nothing from AI or a saved food is logged without the user pressing Save.
- Calm, neutral wording about food. No guilt, no good or bad food labels, no praise for eating less.
- Motion is short (150 to 250 ms) and subtle: button press, screen fade, bar fill after a save.
- Only three celebration moments: meal saved; protein first reaching its target that day after a save; day type changed. At most one at a time, under 1.2 seconds, a few navy and lavender shapes, no text. If meal saved and protein reached happen together, show only protein. None on load, tabs, errors or past days. With reduced motion, show none.

====================================================================
9. ACCESSIBILITY (target WCAG 2.2 AA)
====================================================================
- Touch targets at least 44x44. Text contrast at least 4.5:1.
- Never use colour alone. Every status has an icon and words.
- Visible focus on every control, never covered by navigation, banner or toast.
- Visible labels; errors tied to fields; focus moves to the first error.
- When a removed item or closed dialog had focus, move focus to a sensible next control.
- Status messages are announced to screen readers. The chart has a text table. The slider has minus and plus buttons.
- Works with keyboard, 200% text and 320 width.

====================================================================
10. SAMPLE DATA (fictional; use it exactly and keep all sums correct)
====================================================================
Today: Sat 28 Nov 2026.
Inputs: male, 30, 70 kg, 170 cm, mostly sitting, 4 training days, 60 minutes, moderate, fat loss 0.25, no body fat.
Targets as kcal / protein / carbs / fat. Rest: 1910 / 126 / 232 / 53. Gym: 2190 / 126 / 302 / 53. Weekly average 2070 kcal.
Each item is: name, quantity, then kcal / P / C / F.

Meal 08:10: 419 / 14.4 / 69.6 / 10.5
 Rolled oats, 50 g: 190 / 6.5 / 33 / 3.5
 Banana, 1 piece: 105 / 1.3 / 27 / 0.4
 Milk, 200 ml: 124 / 6.6 / 9.6 / 6.6
Meal 13:05: 618 / 37.3 / 67.8 / 21.1
 Chicken rice, rice only, 1 plate: 360 / 7 / 66 / 7
 Roast chicken, 120 g: 250 / 30 / 0 / 14
 Cucumber, 50 g: 8 / 0.3 / 1.8 / 0.1
Meal 19:30 (new draft): 580 / 16.3 / 62.4 / 29
 Nasi lemak with sambal, 1 plate: 490 / 10 / 62 / 22
 Fried egg, 1 piece: 90 / 6.3 / 0.4 / 7
Meal 21:00 (reaches protein): 380 / 62 / 8 / 10
 Chicken breast and whey, 1 serving: 380 / 62 / 8 / 10

Gym day totals:
 Two meals: 1037 / 51.7 / 137.4 / 31.6. Left: 1153 / 74.3 / 164.6 / 21.4.
 Three meals: 1617 / 68 / 199.8 / 60.6. Left: 573 kcal, 58 g protein, 102.2 g carbs. Fat 7.6 g over.
 Four meals: 1997 / 130 / 207.8 / 70.6. Left: 193 kcal, 94.2 g carbs. Protein 4 g over. Fat 17.6 g over.
Flagged AI item example: Teh tarik, 1 cup: 100 / 3 / 24 / 8.
Saved foods: "Oats with banana", "Chicken rice lunch", "Nasi lemak with egg", with the items above.
Weights (date: reading, 7-day average): 22 Nov: 70.4, 70.40. 23 Nov: 70.2, 70.30. 25 Nov: 70.3, 70.30. 26 Nov: 70.0, 70.23. 28 Nov: 69.9, 70.16. 24 and 27 Nov have no reading.

====================================================================
11. FINAL CHECK BEFORE YOU FINISH
====================================================================
Confirm that: every screen S1 to S13 and its listed states exist; every flow F1 to F18 is clickable with no dead ends; every screen has a way back; all components use the variables and text styles; primary buttons match the reference; totals match section 10; no sign-in or unlisted feature was added; all layouts work at 320 wide. List anything you could not complete.
