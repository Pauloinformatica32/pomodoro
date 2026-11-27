# Pomodoro Timer

A simple Pomodoro timer made just for fun and as a small GitHub project.
It is built with plain HTML, CSS, and JavaScript, with no frameworks, dependencies, or backend, so it can be easily hosted on GitHub Pages.

The application helps organize focused work sessions and breaks using the Pomodoro Technique. Settings, tasks, theme preferences, and daily progress are stored locally in the browser.



## Features

- Focus, short break, and long break modes
- Start, pause, reset, and skip controls
- Circular timer progress indicator
- Custom focus and break durations
- Configurable number of Pomodoros before a long break
- Optional automatic start of the next session
- Sound notifications when a session is completed
- Browser notifications
- Daily completed Pomodoro counter
- Pomodoro cycle progress indicators
- Built-in task list
  - Add tasks
  - Mark tasks as completed
  - Delete tasks
- Original light/dark themes plus eight minimalist palettes
- Automatic system theme detection
- Settings, tasks, progress, and theme saved in `localStorage`
- Responsive layout
- Portuguese (Brazil), English and Spanish, with instant language switching

## Technologies

- HTML5
- CSS3
- JavaScript
- Web Audio API
- Notifications API
- Web Storage API (`localStorage`)

## How to Use

1. Select **Focus**, **Short Break**, or **Long Break**.
2. Press **Start** to begin the timer.
3. Use the reset or skip buttons when needed.
4. Open **Settings** to configure:
   - Focus duration
   - Short break duration
   - Long break duration
   - Number of Pomodoros before a long break
   - Automatic start of the next session
   - Sound notifications
5. Add tasks in the **Tasks** section and mark them as completed while you work.
6. Use the palette button to open Appearance and choose a theme.

## Default Settings

| Setting | Default |
|---|---:|
| Focus | 25 min |
| Short break | 5 min |
| Long break | 15 min |
| Pomodoros before long break | 4 |
| Auto-start | Off |
| Sound | On |

## Data Storage

The application uses `localStorage` to save:

- Timer settings
- Tasks
- Daily completed Pomodoro count
- Selected theme

No backend, account, or database is required.

## Themes

The header palette button opens a responsive Appearance dialog with miniature timer/task previews, localized descriptions, and an explicit selected indicator. Dark and Light retain their original palettes; Midnight, Graphite, Lavender, Sage, Coffee, Ocean, Ivory and Rosewood add quiet alternatives. Settings → Appearance uses the same registry and stays synchronized.

Selections apply immediately using the original `pomodoro.theme.v1` string key. Existing preferences need no conversion. Invalid values fall back safely to the system setting. Reset to system default clears the explicit choice and follows system changes. Theme selection never changes timer, task or productivity state.

`js/themes.js` owns the registry and persistence and runs before stylesheets to prevent flashing. `css/themes.css` supplies palette tokens and the appearance dialog styles. The timer selects focus/break tokens through `data-session-mode`. The supplied Ivory accent is darkened for small text contrast. To add a theme, register its unique ID, palette and kind, add matching name/description keys to all three locales in `js/i18n.js`, and override the color tokens in CSS. The reserved `kind` field allows future theme families; no immersive themes are included.

Run `python tests/browser_check.py` for the complete suite, including `tests/themes_check.py`. Set `POMODORO_THEMES_ONLY=1` to run the dedicated appearance matrix. Tests use isolated Chrome profiles and print the screenshot directory. Every theme is captured at desktop and mobile sizes, including its appearance dialog.

The separate **Timer Colors** section provides Follow theme, Single color and Individual colors, a soft curated palette, native pickers, validated three/six-digit HEX fields, and a 0–100% ring glow control. Its circular preview switches modes independently of the live session. Custom colors affect only the timer; label tones and button text adjust for readability, while timer digits and application colors retain the theme. Switching styles retains custom choices. Reset timer restores theme defaults and 24% glow without changing the theme or discarding saved custom colors.

`pomodoro.timerAppearance.v1` stores these settings separately. The synchronous controller validates saved colors/modes and clamps numeric glow values; malformed fields fall back safely. Dedicated `--timer-*` properties isolate the timer from global accents. Run the full suite above, or set `POMODORO_TIMER_COLORS_ONLY=1` for `tests/timer_colors_check.py` coverage.

## Languages

Open Settings and expand **Idioma / Language** to choose Português (Brasil),
English or Español. The selection applies immediately, without restarting the
timer or saving other settings, and is stored in `pomodoro.language.v1`.
On the first visit, the app uses the browser language (`pt`, `en` or `es`,
including regional variants), falling back to Brazilian Portuguese.

`js/i18n.js` contains a separate dictionary for each language, a `t(key, values)`
helper, and translation of HTML marked with `data-i18n` attributes. Missing keys
fall back to Portuguese. `js/script.js` refreshes dynamic labels and notifications
using the same helper. Task names are user content and are never translated.
The document's `lang` attribute follows the selected language.

## Local verification

With Python 3 and Chrome installed, run `python tests/browser_check.py`.
The test uses an isolated temporary browser profile, verifies the timer, tasks,
themes, language detection, live translations, persistence and responsive layout,
and stores screenshots in the temporary folder printed at the end.
Browser notifications are simulated; audio checks verify Web Audio creation.

## Screenshot

![Pomodoro Timer](Screenshot.png)

## License

This project is licensed under the MIT License.


## Local productivity analytics

Use the statistics icon in the header to open the analytics workspace. Its
sections share inclusive recorded-local date filters. Dashboard navigation never
changes the timer. All charts use native SVG/CSS; no network or accounts are used.

The modular implementation is in `js/analytics-store.js` (ledger and backup
validation), `js/analytics-model.js` (pure aggregations), `js/analytics.js` (workspace)
and `css/analytics.css`. Existing task and timer modules remain the source of truth.

`pomodoro.analytics.v1` stores `{version: 1, recordingSince, sessions, events}`.
Sessions have stable IDs, mode, state, start/end timestamps, initial task snapshot,
interruption reason, and measured active segments. Segments contain epoch-based
start/end timestamps, integer milliseconds, recorded-local date/hour/UTC offset,
uninterrupted-run ID, and task metadata snapshots. Segments split at hour and
midnight boundaries. Task events capture creation, edits, completion, reopening
and deletion, with the task estimate and lifetime actual duration at that instant.
Deleting a task does not delete its historical snapshots. Current task counts and
the completion-rate denominator exclude deleted tasks and are explicitly labelled
as current status. Historical completed-task counts use distinct task IDs in the
selected period. Streaks cover all recorded history, and any positive focus counts
as an active day; the current streak may end today or yesterday.

Average daily focus includes calendar days with zero recorded focus after recording
began. Average session duration uses active segments in the selected period;
uninterrupted focus groups reset at pauses. Planning accuracy uses the latest
recorded completion per task in the range, excludes tasks without valid estimates,
and classifies a difference within 10 percent inclusive as within-estimate. Mean
absolute error averages absolute per-task errors; total absolute difference is the
absolute difference between aggregate estimated and actual durations. Completion
snapshots, rather than current task edits, determine historical planning results.

The timer measures monotonic elapsed time rather than assuming every callback is
one second. Delayed/background callbacks catch up only to the remaining session
length. Paused, stopped, and offline time are excluded. Time running in a background
tab counts as focus: browser APIs cannot reliably infer whether someone is working
away from the keyboard or physically idle. No keyboard-inactivity heuristic is used.
Reloads retain measured totals and recover an unfinished session as interrupted at
its last checkpoint; offline time is never invented. History and task totals are
batched roughly every 15 seconds, plus explicit actions/page-exit checkpoints.
A crash can lose up to the unsaved interval. Browser/OS suspension where the
monotonic clock stops cannot be reconstructed. Concurrent editing in multiple tabs
is not coordinated; use one active timer tab.

Earlier task totals are preserved without fabricating dates, sessions or completion
events. Coverage starts with installation of this ledger. Dates/hours retain their
recorded local buckets across timezone changes; displayed session timestamps use
the current timezone. Exports include selected-range CSV statistics and the complete
versioned historical JSON ledger. CSV text is escaped against spreadsheet formulas.
Import validates structure, timestamps, durations, offsets, snapshots and size limits,
merges by stable ID, skips existing IDs, and does not overwrite tasks or settings.
Imported unfinished sessions become interrupted. Invalid backups fail as a whole;
quota failures leave the prior in-memory ledger intact. Imports are limited to 10 MB
and 100,000 combined session/event records. Existing same-ID records take precedence.

Clearing requires explicit confirmation and only clears the analytics ledger, keeping
tasks, their lifetime totals, timer settings and preferences. Export a backup first
if you need to restore history. Storage errors leave recording usable in memory with
a visible warning; export before leaving. Browser-local storage is finite and is
not a substitute for a backup.

Run `python tests/browser_check.py` for all regressions (including analytics), or
`python tests/analytics_check.py` for the dedicated analytics suite. Both use isolated
Chrome profiles and test-only synthetic fixtures; production has no demo statistics.


## Study and focus methods

Use the compact method button above the timer to inspect or apply Classic Pomodoro
(25/5, 15-minute long break every four focus sessions), Microfocus (12/3), Structured
Focus (24/6), Extended Focus (50/10), Immersion (90/20), Flowtime, or Custom. All
compatible duration/cycle fields can be edited. Named personal presets are saved
locally (up to 30). Restore Default Values resets the selected draft; Apply confirms
it. Opening or translating the method dialog does not interrupt the timer. Applying
another configuration during an active or paused session requires confirmation,
checkpoints measured partial work, and records the old session as interrupted.
Existing legacy custom durations migrate to Custom instead of being discarded.
New installations default to Classic. Existing settings controls remain synchronized.

`js/methods.js` owns the registry and validated `pomodoro.methods.v1` structure:
`{version, selected, overrides, presets, cycle, preferences}`. Method-local cycle
progress survives reloads; applying another configuration starts a fresh cycle. `js/method-ui.js` implements
the native dialogs, optional reflection form, and selector; `css/methods.css` reuses
the application palette. `js/method-analytics.js` supplies descriptive comparisons
and a local preference-matching heuristic. No external API is called by these features.

Flowtime counts up measured active focus milliseconds, excluding pauses and offline
time. Finish Focus records a successful manual ending, then suggests a break using
`round(activeFocusMinutes * breakRatio)`, bounded to 1-120 minutes. The editable
ratio defaults to 20 percent, and the suggested break can be adjusted before starting.
The formula, rounding and bounds are app-specific practical choices, not an optimal
or directly validated protocol. A Flowtime focus has no automatic time target.
A manually completed Flowtime focus is distinct from reset/skipped/reload-interrupted
focus. It does not increment fixed-duration Pomodoro counters or task Pomodoro
estimates; actual task time and method session statistics are still recorded. Breaks
remain countdown timers. Auto-start remains available after a completed break.

Research notes are translated in Portuguese, English and Spanish and include uses,
limitations and DOI links. Studied schedules are distinguished from adaptations:

- [Biwer et al. (2023)](https://doi.org/10.1111/bjep.12593): studied 12/3 and 24/6.
- [Albulescu et al. (2022)](https://doi.org/10.1371/journal.pone.0272460): meta-analysis
  of micro-breaks, with small well-being effects and no significant overall performance effect.
- [Smits et al. (2025)](https://doi.org/10.3390/bs15070861): compared 25/5, Flowtime and
  self-regulated breaks; task completion and flow did not differ between groups.
- [When to Take a Break (2026)](https://doi.org/10.3390/bs16071158): compared 12/3 with
  self-regulated breaks; learning-test performance did not significantly differ.

The 50/10 and 90/20 presets are practical adaptations, not directly validated optimal
protocols. Classic long-break cycles are conventional extensions. Customized timings
are adaptations. The Flowtime implementation is not a replication of a published
protocol. No duration is presented as optimal for everyone, and focused time is not
a measure of learning outcomes or a diagnosis of attention conditions.

Each new historical session contains an immutable `method` configuration snapshot
and optional `ratings`. Legacy sessions without these fields remain Unknown rather
than being guessed as Classic. Completion events retain associated method snapshots
from actual recorded task work; a multi-method task may appear under multiple methods.
The Study Methods analytics tab separates configurations and shows measured focus,
average active session time, completed/interrupted sessions, manual Flowtime endings,
completion rates, task associations, completion-time planning results, and self-reports.
Completion rate excludes running/paused sessions and compares only terminal focus
sessions ending in the selected range. These are observational descriptions, not
rankings of effectiveness; methods with different target lengths are not equivalent.
Historical JSON backups include the snapshots/ratings; the preset library and opt-in
preferences remain in their separate local setting, rather than the analytics backup.

Suggestions and ratings are independently disabled by default. Optional suggestions
use all recorded method history, require at least ten measured terminal focus
sessions overall and five in an available configuration, then match the user's
preferred duration/style. Every suggestion gives its sample size, descriptive
completion rate and preference-based reason. It never selects the most total minutes
as the most productive method. Optional concentration/fatigue ratings use a 1-5
self-report scale, may be skipped, and are not clinical assessments. Disabling ratings
stops collection but preserves previously saved historical ratings. Neither feature
sends user information elsewhere or makes medical or learning-outcome predictions.

Run `python tests/methods_check.py` for dedicated method coverage. The complete
`python tests/browser_check.py` suite also includes method and analytics checks,
using isolated browser profiles and synthetic fixtures only in tests.

## Experimental immersive theme

Appearance includes **Lo-fi Midnight** (`lofi-midnight`), the first and only
experimental immersive theme. The existing theme registry, palette tokens, timer
colors, dialogs and layout remain shared with the ten minimalist themes. Theme
changes do not touch timer/session state, tasks, methods or analytics.

`css/immersive.css` provides the indigo palette, translucent blurred panels,
soft lavender borders and inset/shadow highlights. The fixed environment uses
the supplied room wallpaper, retaining the artwork and proportions. The original
`assets/themes/lofi-midnight/Estudo Acolhedor sob a Chuva Noturna.webp` is preserved
unchanged (the supplied directory contained that WebP rather than `background.png`).
The generated `background.webp` (1672 × 941, about 302 KB) and
`background-mobile.webp` (960 × 540, about 114 KB) are display copies. Rebuild with
`python tools/prepare_midnight_wallpaper.py`, which uses local Chrome's image
encoder and the existing standard-library test CDP client. It prefers
`background.png` if supplied later and verifies that the source hash is unchanged.

The bitmap and effect-only SVG inside `.midnight-scene` share the original
1672 × 941 coordinate system and one proportional cover/crop transform. Rain is
clipped to the window panes, extra wisps rise above the painted mug, and a gentle
glow overlays the desk lamp's existing light. Objects are all part of the wallpaper;
the old illustrated lamp, cat, desk, mug and skyline have been removed. The painted
cat remains still; its pixels are never warped or duplicated. Future artwork
replacements must update the scene aspect ratio and effect coordinates together.
No remote assets, video, audio or runtime dependencies are required; all asset
paths are relative for GitHub Pages. Minimalist themes do not load the wallpaper.

The compact Environment section appears only for this theme. Its independent
`pomodoro.environment.v1` preference stores `{panelOpacity, dim, blur, intensity}`:
panel opacity 40–100% (default 55%), background dim 0–80% (default 18%), glass
blur 0–30 pixels (default 16), and
`off` / `low` / `full` animation intensity (default `low`). Finite numeric values
are clamped; malformed data and unknown enum values use safe defaults. Storage
failures retain the in-memory appearance and display a translated warning;
cross-tab storage events synchronize these preferences. Existing theme and timer
appearance storage keys retain their formats. Reset to system default changes
the selected theme, retaining independent environment and timer color choices.
Reset Environment Defaults changes only these four environment fields. Existing
explicitly saved opacity, dimming and animation values remain unchanged; older
records receive the new blur default in memory without rewriting their storage.

The purple-blue gradient uses the opacity control on every outer glass surface,
including the header and introductory panel. Dialogs keep at least 76% reference
opacity for forms and dense reports. Controls and recommendation sections use
translucent fills without nested blur. At extreme transparency with little dimming,
a backdrop brightness bound protects small text; the new defaults transmit full
background brightness. Each outer surface uses one configurable blur and 115%
saturation. Mobile uses shorter shadow bounds while honoring the full blur slider.
The timer's two soft ring shadows and selected-mode illumination use the active
timer color and its existing glow setting; zero glow removes colored shadows.

Only three lightweight CSS loops animate the effects. Low intensity reduces
movement frequency and rain opacity; Off and `prefers-reduced-motion` disable
them. Hidden documents pause decorative animation via a separate visibility
handler without pausing the timer. Decoration is inert and hidden from assistive
technology. Unsupported backdrop blur falls back to a 96% opaque purple surface
for reading. On narrow screens the smaller WebP and shorter panel shadows limit rendering
cost; the proportional crop favors the desk and mug. The full original composition
cannot fit every viewport without cropping, so all objects may not be visible at
once. The background itself is static; only small overlay transforms/opacity animate.

`python tests/browser_check.py` includes the immersive regression tests and the
expanded eleven-theme matrices for existing UI features. Set
`POMODORO_IMMERSIVE_ONLY=1` to run the focused environment checks with that same
browser harness. Screenshots and synthetic data use an isolated Chrome profile.
The glass checks measure 4.5:1 text contrast against screenshot pixels from the
actual composited gradient/wallpaper, rather than assuming opaque solid panels.
They also cover blur persistence, old explicit preferences, environment-only reset,
the non-blur fallback and glow strength with independent timer colors. Use
`POMODORO_GLASS_CAPTURE=before` before a visual change, then `after`, with that
same browser harness for fixed-size desktop/mobile/dialog captures and a local
`.test-artifacts/midnight-glass/comparison.html` side-by-side comparison. The capture
check compares layout coordinates and wallpaper hashes and verifies all ten
minimalist styles against the core stylesheet with immersive CSS disabled.
