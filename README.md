# Pomodoro Timer — versão personalizada (trabalho do curso)

> **Projeto original:** [Pomodoro Timer](https://github.com/roitonen/pomodoro), de **roitonen** (licença MIT).
> Este repositório é um fork feito para o trabalho prático do curso, com as modificações abaixo.
>
> **Site publicado:** https://pauloinformatica32.github.io/pomodoro/
> **Vídeo de apresentação:** https://drive.google.com/file/d/1_bhK4-897k6bMwAU4nF_Jc4NQ2bYkp4p/view?usp=drivesdk

## Modificações realizadas neste fork

**Funcionais**
- Tradução e interface em português (pt-BR), inglês e espanhol, com troca instantânea de idioma.
- Controles do ambiente por tema: opacidade dos painéis, escurecimento e desfoque do fundo.
- Player minimizável e reguladores padronizados em toda a interface.

**Visuais**
- Sistema de temas expandido (18 temas, incluindo 8 temas especiais/imersivos com cenários ilustrados).
- Animações dos temas especiais mais vivas: a cena inteira "respira" com zoom/deslocamento suaves e os efeitos (chuva, vapor, vaga-lumes, bolhas etc.) ficaram mais visíveis, com intensidade ajustável e respeito à preferência de movimento reduzido do sistema.

**Funcionalidades novas**
- **Wallpaper personalizado:** imagem, GIF ou vídeo do próprio usuário (arquivo ou link direto) como fundo, com escurecimento, desfoque, encaixe na tela (preencher ou mostrar inteiro com fundo desfocado) e salvamento no navegador.
- **Player de música:** playlist com arquivos do usuário salva no navegador (tocar/pausar, anterior/próxima, aleatório, repetir, volume) e sons/trilhas gerados no próprio navegador (lo-fi, jazz suave, chuva, oceano, lareira e ruído marrom), sem arquivos de áudio de terceiros.

---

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

`js/themes.js` owns the registry and persistence and runs before stylesheets to prevent flashing. `css/themes.css` centralizes the base palettes, typography tokens and shared surface styles; immersive stylesheets isolate additional visual skins. There are eighteen themes, including eight immersive environments. Underwater Sanctuary adds a panoramic aquarium room with gentle fish, jellyfish, light and bubble motion. The timer selects focus/break tokens through `data-session-mode`. The supplied Ivory accent is darkened for small text contrast. The registry's `kind`, `environment`, `contrastTarget`, optional `timerContrastBackground` and `timerColors` describe appearance capabilities; the shared controller never branches on individual theme IDs.

There is one functional HTML tree and one implementation each for the timer, tasks, analytics, study methods and recommendations. The shared responsive shell lives in `css/interface.css`; the underwater environment uses a self-contained SVG panorama and lightweight CSS motion. New functional components use the existing palette tokens (`--surface`, `--surface-soft`, `--text`, `--text-dim`, `--border`, `--accent`) and `--font-ui`. Use `.panel` for an outer panel or dialog; `.theme-surface` opts an existing frame into immersive surface styling without changing its minimalist appearance. New panels automatically receive the active theme, including environment opacity/blur and the higher dialog opacity bound. Inner controls keep using surface tokens without another backdrop blur.

To add a theme later, register its ID, preview palette and capabilities, add name/description keys to all three locales in `js/i18n.js`, and define its visual tokens in `css/themes.css`. Immersive glass uses `--panel-background` as its opaque fallback and `--glass-start`, `--glass-end`, and optional `--glass-brightness` for the supported gradient. Wallpapers, panel finishes, timer decorations and animations belong in visual CSS or inert SVG layers. Keep decorative layers `data-theme-decoration`, `aria-hidden="true"` and `inert`; their descendants cannot receive pointer events. Pseudo-elements must also be non-interactive. Never clone functional markup, bind theme-specific functional listeners, or add theme branches to productivity modules. Timer appearance and environment preferences retain their independent storage keys and formats.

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

Appearance includes **Lo-fi Midnight** (`lofi-midnight`), the first
experimental immersive scene. Forest Retreat, Kawaii Café and Warrior's Refuge are also available (see below). The existing theme registry, palette tokens, timer
colors, dialogs and layout remain shared with the ten minimalist themes. Theme
changes do not touch timer/session state, tasks, methods or analytics.

`css/themes.css` defines the indigo palette; `css/immersive.css` provides translucent blurred panels,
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
expanded eighteen-theme matrices for existing UI features. Set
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

## Forest Retreat

**Forest Retreat** (`forest-retreat`) reuses the same functional HUD, environment
controller, timer colors, task manager, analytics, study methods and recommendation
interfaces. Its visual CSS lives in `css/forest-retreat.css`; palette/glass tokens
remain in `css/themes.css`. No functional controls or event handlers are cloned.

The supplied `assets/themes/forest-retreat/Refúgio Florestal ao Sol da Manhã.webp`
is preserved unchanged (1672 × 941; SHA-256
`eb6f1f42c32a9dbfd7ea517505a449488480e51902261b3d532dcee08240ac1c`).
`background.webp`, `background-mobile.webp` and `thumbnail.webp` are proportional
display copies, approximately 603 KB, 222 KB and 45 KB. Rebuild them with
`python tools/prepare_midnight_wallpaper.py --theme forest-retreat`. That optional
argument leaves the original Midnight tool behavior unchanged. No image generation,
remote fonts, image downloads or additional dependencies are used.

Forest uses moss/olive glass, warm ivory text, pale-green borders, inset highlights,
and local Georgia serif headings/digits with sans-serif controls. Defaults are 55%
opacity, 16px blur and 18% dimming; complex dialogs use at least 88% reference
opacity. Nested analytics cards use tinted fills rather than additional backdrop
blur. A backdrop brightness bound protects text at the clearest settings.
Without blur support, the shared surface engine uses an opaque green fallback.
If the wallpaper fails, a static forest-colored gradient remains behind the HUD.

The independent SVG files `timer-landscape.svg`, `task-landscape.svg` and
`sprout.svg` provide the clipped timer mountains/pines, a task-panel woodland
clearing with a deer, and botanical details. CSS pseudo-elements are non-interactive;
the task landscape occupies normal flow after the controls/list. The **Decorative
HUD** switch removes these decorations without changing wallpaper, glass, timer
colors, tasks or other functionality.

`pomodoro.environment.forest-retreat.v1` stores the existing environment fields plus
the boolean `decorativeHUD` (default true). Forest preferences are independent of
Midnight's unchanged `pomodoro.environment.v1` record. The shared controller handles
validation, reset, storage failure, cross-tab sync and immediate application for
both. Resetting Forest's environment restores its HUD decoration and four environment
defaults; resetting the selected theme does not delete either theme's preferences.

The wallpaper and outdoor SVG effects share one proportional 1672 × 941 cover
transform. Portrait crops favor the stream and coffee mug (65% horizontal crop);
some artwork necessarily lies outside narrow viewports. Small pollen motes, soft
sunlight variation, water highlights and occasional falling leaves are clipped to
the painted window/stream. The camera and wallpaper never move. Low reduces motion
frequency and mote density; Off/reduced-motion disable animations, and hidden tabs
pause them. Painted steam and foliage remain still: no separated artwork exists
to animate them without duplicating or distorting the supplied composition.

The gallery requests the thumbnail only while open. Full wallpaper assets load
only when Forest is active; the mobile variant is used below 600px. All paths are
relative for GitHub Pages. The environment remains inert and hidden from assistive
technology, with no pointer or keyboard targets in decorative layers.

Run `python tests/browser_check.py` for the complete eighteen-theme regression suite,
or set `POMODORO_FOREST_ONLY=1` for `tests/forest_check.py`. The focused check covers
selection, lazy loading, unchanged source hash, independent preferences, active
sessions, HUD toggle, timer colors, large/empty lists, composited contrast,
desktop/mobile/locales, reduced motion, visibility and a blocked-wallpaper fallback.
It captures `forest-desktop-hud-on/off.png`, `forest-mobile-hud-on/off.png`, large-list,
Appearance, Methods and missing-wallpaper screenshots in the printed artifact folder.

## Kawaii Café

**Kawaii Café** (`kawaii-cafe`) adds a light immersive skin to the same functional
interface and shared environment controller. The supplied directory is spelled
`assets/themes/kawai-cafe` (one “i”); the original file is
`Café Kawaii de Estudo à Chuva.webp`, 1672 × 941, SHA-256
`85120b1505c1f2cebc28086e468fdd2ec5afd0c9d59c5e879ba448db7738b502`.
The original remains unchanged. Desktop/mobile WebP display copies are about
481/172 KiB; the 35 KiB thumbnail loads only in the open gallery. Rebuild only
these derivatives with `python tools/prepare_midnight_wallpaper.py --theme kawaii-cafe`.

`css/kawaii-cafe.css` owns the cream/pink glass, rose borders, rounded local system
typography, cocoa text and decorative SVGs. Defaults are 60% panel opacity, 16px
blur, 8% dimming, Low motion and Decorative HUD enabled. Dense dialogs use at
least 96% reference opacity; nested panels avoid extra backdrop blur. Light-glass
brightness protection increases at minimum opacity. Missing artwork leaves a
pastel gradient; browsers without backdrop blur receive a near-opaque cream fill.

Timer petals and the flower/cup mask follow the current timer color, including
custom colors and glow. The cat, petals and tiny hearts occupy normal flow below
the task controls/list. Decorative HUD removes these ornaments without changing
the shared interface. Preferences use `pomodoro.environment.kawaii-cafe.v1`,
independently of Forest and Midnight. Wallpaper URLs live only on their active
theme's own layer; declarative CSS loading cannot apply a late image to another
theme. Inactive scenes have no image and their effects pause.

Rain and occasional petals are clipped to the painted left window panes. Faint
steam sits above the foreground mug; pendant-light opacity varies gently. The
artwork already includes static steam, blossoms and lights, which remain intact.
All effects share the wallpaper's cover transform; the portrait crop favors the
foreground mug and necessarily hides much of the left window. There is no camera
movement, full-screen rain, external font or new runtime dependency. Off/reduced
motion disables animations; hidden tabs pause decorations without stopping work.
Native desktop notifications retain the operating system's styling.

Run the full suite with `python tests/browser_check.py`, or set
`POMODORO_KAWAII_ONLY=1` for focused Kawaii integration tests and
`POMODORO_WALLPAPER_ONLY=1` for decoded/composited wallpaper switching tests across
all eight immersive themes. The full suite includes all supported languages,
mobile/desktop contrast, independent settings, timer continuity and custom colors,
HUD/large lists, reduced motion, failed artwork loading and screenshots.

## Warrior's Refuge

**Warrior's Refuge** (`warriors-refuge`) uses the approved
`assets/themes/warriors-refuge/Cavaleiro Solitário no Pântano Sombrio.webp`.
The 1671 × 941 original remains unchanged; SHA-256:
`e3f3fda98c5df241566a3dbdef41199050c30a7f1f6d6179314688548c5bf420`.
Proportional desktop/mobile WebP copies and the gallery thumbnail are about
174/60/10 KiB. The optional rebuild command is
`python tools/prepare_midnight_wallpaper.py --theme warriors-refuge`. Encoding
resizes only the mobile/thumbnail copies; no lighting, contrast or color edits
are applied. Runtime wallpaper layers have no brightness filter or animation.

`css/warriors-refuge.css` supplies dark green/charcoal/brown glass, thin bronze
borders, parchment text and local Georgia/Palatino headings and digits. Defaults
are 50% panel opacity, 14px blur, 3% dimming, Low animation and Decorative HUD on.
Complex dialogs use at least 92% reference opacity, with no extra blur on nested
cards. Only panel backdrops are toned down to protect text over the bright fire;
the dark wallpaper is not brightened. Missing art leaves a dark swamp gradient.

Decorative SVGs occupy inert, non-interactive HTML wrappers. The timer contains
a thin ornamental circle, sparse runic marks, lower woodland and a miniature
animated campfire; its colors follow the current timer color and glow settings.
The task footer remains in normal flow below all functional content, adding a
sword/shield, woods and tiny fireflies without changing task terminology or logic.
The HUD switch removes these layers, compass and empty-state ornaments while
keeping the shared functional timer, task list, palette and wallpaper.

Environmental SVGs share the artwork's exact 1671:941 crop: tiny rising embers,
localized firelight, sparse fireflies, low mist/reflections over right-side water
and faint cup steam. The painted campfire is never covered with a duplicate flame;
the warrior and camera remain still. Portrait crops favor the warrior, campfire and cup,
so some distant water effects necessarily leave the viewport. Painted flames and
steam remain static underneath the subtle overlays. There is no rain or whole-screen
lighting variation. Off, reduced motion and hidden-tab pausing use the same engine
for both environmental layers and HUD decorations via `data-environment-animation`.
Native desktop notifications retain system styling.

Preferences use `pomodoro.environment.warriors-refuge.v1`, independent from the
other immersive themes. Wallpapers are lazy, use relative GitHub Pages paths and
remain scoped to their active scene, preserving the disappearing-wallpaper fix.
The shared renderer accepts scene-local native dimensions; earlier scenes keep
their original 1672:941 geometry. No functional HTML or application logic is cloned.

Run `python tests/browser_check.py` for the complete eighteen-theme suite.
`POMODORO_WARRIORS_ONLY=1` runs the focused source/darkness, controls, preferences,
HUD, custom colors, active timer, long lists, responsive/language/contrast/motion
and failed-wallpaper checks. The printed artifact folder includes desktop/mobile
`warriors-1440-hud-on/off.png` and `warriors-390-hud-on/off.png`, populated task,
dialog and fallback screenshots. `POMODORO_WALLPAPER_ONLY=1` exercises decoded and
visibly composited artwork through switches/reloads across all eight immersive themes.

### Lunar Dreams

`lunar-dreams` adds a fifth immersive environment over the shared timer, tasks,
analytics, study methods and recommendation interface. Its isolated skin is
`css/lunar-dreams.css`; the existing environment controller owns all preferences
and lifecycle behavior. The original `assets/themes/lunar-dreams/Contemplação Cósmica Cyberpunk.webp`
is used directly for both responsive wallpaper and gallery preview, with no
re-encoding, retouching or alternative composition. SHA-256:
`65d35e8f5e8b32c21d53211c4bbcbea582680c27c2b3fd7c115e12b036a71c88`.

The initial glass settings are 50% opacity, 2% dimming and 14px blur, stored in
`pomodoro.environment.lunar-dreams.v1`. Dialogs use at least 94% glass opacity.
Custom timer colors override default cyan/magenta ring colors and glow remains
user-controlled. Decorative HUD hides the independent 90-second orbital point,
segmented markings, lunar horizon, wireframe planet and constellations.

Environmental SVG effects share the original 1672 × 941 coordinate system and
responsive cover transform. Conservative sky clips exclude Earth, the character
and terrain. Asynchronous stars twinkle slowly; a rare shooting star appears
only at Full intensity. Nebula brightness, a thin fixed atmospheric limb and
existing clothing accents receive subtle opacity changes. The camera, bitmap,
Earth and character never move. Reduced motion and Off provide a static mode;
hidden tabs and inactive themes pause animations. No separated artwork is
available, so no character movement or animated Earth/cloud layer is attempted.
Portrait view uses the same centered artwork crop rather than a modified image.
Native desktop notifications retain the operating system's appearance.

Run `python tests/browser_check.py` for the full eighteen-theme suite, including
all eight immersive wallpapers and the ten minimalist themes. For focused checks,
set `POMODORO_LUNAR_ONLY=1`. `tests/lunar_check.py` verifies the original hash,
lazy loading, preferences, timer continuity, HUD controls, long task lists,
custom colors/glow, rendered contrast, three languages, dialogs, responsive
effect alignment, motion controls and missing-image fallback. The reported
artifact directory includes `lunar-1440-hud-on.png`, `lunar-1440-hud-off.png`,
`lunar-390-hud-on.png`, `lunar-390-hud-off.png`, populated tasks and dialogs.
The wallpaper regression also exercises Lunar Dreams through reloads and
rapid switching under delayed downloads, comparing actual composited pixels.

Validation on 2026-12-03: the focused Lunar run and the complete
`tests/browser_check.py` regression suite passed (exit code 0). No assertions
were removed or relaxed. The suite covers fifteen themes, three languages,
three timer modes, desktop/mobile layouts, decoded and composited wallpapers,
rapid switching, persistence, independent preferences, HUD controls, custom
colors/glow, active timers, task CRUD and long lists, analytics, methods,
recommendations, keyboard accessibility, rendered contrast, reduced motion,
hidden tabs and missing wallpapers. `git diff --check` also passes.

Changed implementation files: `index.html`, `js/themes.js`, `js/i18n.js`,
and the new `css/lunar-dreams.css`; documentation: `README.md`.
Regression files: `tests/browser_check.py`, `tests/immersive_check.py`,
`tests/wallpaper_switch_check.py`, `tests/themes_check.py`,
`tests/analytics_check.py`, `tests/methods_check.py`,
`tests/recommendations_check.py`, and the new `tests/lunar_check.py`.
The supplied WebP is unchanged. No dependencies were added.

Full-run screenshots are in `.test-artifacts/pomodoro-ui-e7li78h4/`, including
the four desktop/mobile HUD-on/off captures, populated tasks, appearance,
analytics, methods and missing-wallpaper states. Artifacts are ignored by Git.
No commit, push or deployment was performed.

### Cosmic Serenity

`cosmic-serenity` is the sixth immersive environment. Its natural astronomical
identity uses deep-blue/violet glass, desaturated lavender borders and restrained
cyan/bronze accents. Georgia/system serif headings and tabular timer numerals
need no external fonts. The shared functional interface and environment engine
remain in place; only inert decorative markup and appearance definitions are added.

The approved `assets/themes/cosmic-serenity/Nebulosa Cósmica com Galáxia Espiral.webp`
is used directly, unchanged, for wallpaper and gallery preview. Its native
dimensions are 1671 × 941 and SHA-256 is
`4e910e23c7f8fd8fd3aa76a72451ef13d5d74c614e1cf96d7181a04200187089`.
There is no re-encoding, color correction, saturation increase, bitmap filter,
camera movement, zoom, rotation or simulated wallpaper parallax. Active-scene
CSS URLs preserve lazy loading and the disappearing-wallpaper fix.

Defaults are 46% panel opacity, 0% wallpaper dimming and 14px blur, stored in
`pomodoro.environment.cosmic-serenity.v1`. Only panel backdrops receive a
brightness reduction for contrast; this skin omits the shared panel saturation
increase. Complex dialogs use at least 94% glass opacity. Existing timer color
and glow controls keep overriding the theme's functional ring defaults.

The environment has independent layers of ten slowly twinkling star points
(9–13 seconds), six dust particles at Low quality and twelve at Full quality
(73–89 seconds, at most seven artwork pixels of drift), and two masked local
cloud glows (61/79 seconds). A mask excludes prominent galaxies and pillars,
including an explicit exclusion around the small central galaxy. Every overlay
shares the bitmap's native-coordinate responsive cover transform. Two rare
shooting stars appear only at Full quality. The shared decoration initializer
chooses separate random periods (101–181 and 149–229 seconds) and phases once
per document, without scheduling any JavaScript timers. The combined cadence
is asynchronous; individual periods remain fixed until reload.

The optional timer HUD adds astronomical markings, a small static lower nebula,
stardust and two independently orbiting points (113/89 seconds). The task HUD
places a small spiral galaxy, tiny stars and constellations in reserved space
below functional content. Turning Decorative HUD off removes both decorative
layers. Off/reduced motion provides a static composition, hidden tabs and
inactive themes pause animation, and Low quality removes half the dust and
both shooting stars. The wallpaper, galaxies and pillars remain stationary.
No separated artwork is available, so independently moving nebula textures
are deliberately omitted. Portrait screens use a centered cover crop of the
original image. Native desktop notifications retain system styling.

Run `python tests/browser_check.py` for the complete eighteen-theme suite
(eight immersive and ten minimalist). `POMODORO_COSMIC_ONLY=1` runs focused source
hash, lazy loading, preferences, live timer, custom colors/glow, minimum-opacity
rendered contrast, HUD, long-list, locale/dialog, crop/mask, motion and failed-image
checks. It also verifies randomized shooting-star timing bounds, particle quality
limits and independence of orbital animation from actual timer progress.
The new test is `tests/cosmic_check.py`; existing assertions are retained.
Screenshots include `cosmic-1440-hud-on.png`, `cosmic-1440-hud-off.png`,
`cosmic-390-hud-on.png`, `cosmic-390-hud-off.png`, populated tasks, dialogs
and a missing-wallpaper fallback.

Implementation files for this addition: `index.html`, `js/themes.js`,
`js/i18n.js`, and new `css/cosmic-serenity.css`; documentation: `README.md`.
Regression files: `tests/browser_check.py`, `tests/immersive_check.py`,
`tests/wallpaper_switch_check.py`, `tests/themes_check.py`,
`tests/analytics_check.py`, `tests/methods_check.py`,
`tests/recommendations_check.py`, and new `tests/cosmic_check.py`.
The existing Lunar Dreams files and supplied wallpapers are preserved.

For targeted reruns, set `POMODORO_CHECKS` to a comma-separated list of existing
feature modules, for example `themes_check,timer_colors_check,cosmic_check`.
The runner validates module names and executes each module's complete assertions;
the default full-suite path remains available. The system-color reset test now
waits for the asynchronous media-query outcome with a bounded poll, retaining
the original exact `dark` theme assertion instead of relying on a fixed 100 ms
sleep after screenshot-heavy checks.

Validation on 2026-12-03: the focused Cosmic check passed (exit code 0).
The initial full run passed all six decoded/composited wallpaper checks, rapid
switches/reloads, core timer/task/language checks, shared DOM/listener checks
and the sixteen-theme visual matrices, then stopped at the asynchronous
system-color reset check's fixed 100 ms wait. After replacing that timing
assumption with bounded polling, all eleven feature modules were rerun in full
and passed (exit code 0), including the system reset, timer colors/glow,
shared environment engine, all immersive themes, analytics, methods and
recommendations. No assertions or contrast thresholds were removed or relaxed.
Together these runs completed all checks in the regression suite for six
immersive and ten minimalist themes across Portuguese, English and Spanish,
desktop/mobile, three timer modes, active sessions, persistence, independent
preferences, large task lists, motion controls and missing-image fallbacks.
`git diff --check` passes and the supplied image's SHA-256 remains unchanged.

The full-run wallpaper/core captures are in `.test-artifacts/pomodoro-ui-i3jscs84/`.
The successful feature rerun's captures are in `.test-artifacts/pomodoro-ui-6a60yv9k/`,
including all four Cosmic desktop/mobile HUD-on/off images and dialog/fallback
states. Artifacts are ignored by Git. No dependencies, commit, push or deployment
were added or performed.

### Quiet Library

`quiet-library` adds a calm Dark Academia environment using the supplied
`assets/themes/quiet-library/Biblioteca Aconchegante com Livro Fechado.png`
directly. The 1671 × 941 artwork remains unchanged and serves as both the
lazy-loaded wallpaper and the gallery preview. Its isolated skin is
`css/quiet-library.css`; palette, scene effects and decorations stay separate
from the shared timer, task manager, analytics, methods and recommendations.

Warm glass defaults to 50% panel opacity, no extra background dimming and 14px
blur. Roman clock numerals, a thin dial, a small book and bookmark, task-panel
book stack, and a quill mark form the optional decorative HUD. The normalized
SVG scene clips slow rain to the arched window glass, adds restrained steam at
the existing cup and a few dust motes near the desk lamp. A soft candle wash
varies very gently; the lamp, wallpaper and camera remain still. Reduced motion,
hidden tabs, the shared Off control and the decorative HUD toggle retain their
shared behavior.

Preferences use `pomodoro.environment.quiet-library.v1`. Run
`POMODORO_QUIET_LIBRARY_ONLY=1` for the focused check, or
`POMODORO_CHECKS=quiet_library_check` through `tests/browser_check.py`.
The focused run checks artwork loading and fallback, timer color overrides,
independent settings, gallery translations, crop alignment, motion controls
and four desktop/mobile HUD-on/off screenshots.
