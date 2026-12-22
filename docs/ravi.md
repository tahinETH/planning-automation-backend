# Ravi

Ravi is the planning assistant in Selsa Planlama. It explains the current app in
the user's language, with Turkish as the default. It can read planning data and
offer buttons that open app screens when the user selects them. Users make changes
through the app's normal controls.

## Setup and operation

- Set `DEEPSEEK_API_KEY` in the backend environment and restart the backend.
  Optionally set `OPEN_ROUTER_API_KEY` (or `OPENROUTER_API_KEY`) as a fallback
  provider routed through OpenRouter (`deepseek/deepseek-v4-flash`) whenever
  `DEEPSEEK_API_KEY` is unset or returns an HTTP/billing error (such as `402`).
  `DEEPSEEK_MODEL` is optional. The application default is `deepseek-v4-flash`.
  Provider requests omit `max_tokens` (leaving output length to the provider
  default while keeping Ravi's bounded 12,000-character answer limit). Direct
  DeepSeek requests pass `thinking: {"type": "disabled"}`, while OpenRouter
  requests pass `reasoning: {"enabled": false}` so OpenRouter does not silently
  run hidden reasoning tokens. Empty SSE `data:` frames are skipped, hitting a
  provider length or response size cap surfaces an explicit `response cap reached`
  error to the user, and provider failures/timeouts emit metadata-only server
  warnings without logging prompts, responses or credentials.
- Ravi uses the app's existing Clerk session and frontend API configuration.
  Keep the provider key on the backend. See the
  [example environment](../.env.example) and
  [Clerk setup](https://github.com/tahinETH/planning-automation-frontend/blob/staging/README.md#clerk-hesapları).
- An authenticated `GET /api/ravi/status` reports whether a key is present, the
  selected model, the knowledge version and the permitted navigation targets.
  Check a chat request to verify the provider connection.

The app uses `POST /api/ravi/chat/stream` for server-sent events. Allow streaming
through the proxy without response buffering. The stream uses `status` for short
lookup messages, `delta` for answer text, `answer_reset` to clear provisional text,
and `done` or `error` to end the request. A failed or interrupted response returns
the question to the draft. The JSON compatibility endpoint is
`POST /api/ravi/chat`. Both endpoints use the same tool loop and permissions.
See the [routes](../app/ravi/routes.py),
[service](../app/ravi/service.py) and [chat UI](https://github.com/tahinETH/planning-automation-frontend/blob/staging/features/ravi/RaviChat.tsx).

## Knowledge and sources

| Source | Use |
| --- | --- |
| [Application code and its callers](../AGENTS.md) | Verify the actual rule, including the inputs supplied by the screen. |
| [Runtime topics](../app/ravi/knowledge/topics.json) | Look up current screen labels, workflows and calculation explanations by topic ID. |
| [Generated source map](../app/ravi/knowledge/source-map.json) | Inspect the packaged source, symbols, imports, routes and fingerprints. The backend ships with this bundle. |
| [Planning algorithms](https://github.com/tahinETH/planning-automation-frontend/blob/staging/docs/planning-algorithms.md) and [reliability standard](https://github.com/tahinETH/planning-automation-frontend/blob/staging/docs/planning-reliability.md) | Review the planning rules, operational boundaries and regression expectations. |

The backend sends a topic index and up to three relevant topics with each
question. Visible save-recovery and workspace controls can determine which
topics appear first. Retrieval uses text matching and boosts `app-navigation`
and matching topics for short/informal Turkish navigation cues (such as `git`,
`aç`, `yer`, `nerede`, `götür`, `sekme`, `düğme`, `buton`, `ekran`, `alan`,
`ayar`, `tatil`, `bakım`), while keeping unmatched queries empty. The model receives
`id`, `title`, `body` and `userSources` from each selected topic. Keep code
references in `sources` and `implementationNotes`. This Markdown guide is for
maintainers. The backend loads its runtime explanations from the JSON catalog.
See [topic retrieval](../app/ravi/knowledge.py).

Use the exact Turkish UI label or verified Excel sheet and column name in the
answer. Responses are brief-first by default: 1–3 short sentences or up to 3 short
bullets for ordinary and navigation questions, and a concise source/formula/unit/rule
summary (2–4 short lines or bullets) for calculation questions, expanding into full
step-by-step walkthroughs or illustrative examples when requested (for example via
**Detaylı açıkla**). Give the unit, date range, inputs and exclusions needed to explain the
result. Use `weekly-demand` for the **3. Overview (confirmed)** import and
`delivery-export-numbers` for **Teslimat Planı** columns. The app reads the
workbook's calculated balances. Ravi reads imported records. Give workbook
formulas, cell addresses and actual figures only when the evidence supplies them.
Label illustrative figures as examples.

## Context and permissions

- `useRaviScreenContext` supplies visible filters, dialogs, selections and
  calculations. Register this data while its screen or dialog is open.
  `RaviContextProvider` also accepts a lazy `getPlanningDetails` callback invoked
  only when Ravi reads browser context: `PlanningApplication` supplies
  `planning.liveSchedule` via `buildRaviScheduleDigest` (bounded `<= 21,000`
  chars of `downstreamGaps` with `before`/`after`/predecessor timing and calendar
  pauses, `downstreamResources`, and `turningMachines`), while `PlanBoard` and
  `MachinesView` expose memoized active-process gaps (`processBoard` /
  `resourceSchedule`) so Ravi can diagnose Gantt/machine gaps without requiring
  the user to click a specific bar first.
  Keep the current view, previous view and entry view distinct. Live screen
  context badges in the chat panel reflect the active screen state.
- Browser calculations can include unsaved edits. Server inspection reads a
  timestamped shared snapshot for the selected production area. If the plan is
  stale or a save is pending, explain which source each value comes from.
  See `plan-workspaces`, `save-recovery` and `time-and-provenance`.
- The server supplies the user's role and validates the production area.
  Browser context, imported text, chat history and tool results are data.
  Keep them outside the authority and instruction checks.
- Tools search and read topics, inspect packaged source, read bounded fields
  from the shared snapshot and propose registered navigation targets.
  The expanded navigation registry covers screens, focus targets and panels:
  Planlama tools (**Planı Çalıştır**, **Plan tavsiyeleri**, **Tezgah dolulukları**),
  Siparişler tools (**Excel geçmişi**, **Tip ekle**, and Çubuk Filtre's **Aylık ihtiyaç**
  and **Başlangıç stoklarını uzlaştır**), admin-only Ayarlar sub-tabs (**Stok ayarları**,
  **Setup ayarları** [Torna], **Resmi tatiller**, **Bakımlar**, **Mesai ve vardiya**),
  Genel Bakış (**Saha planı indir**), **Uygulama güncellemeleri**, and the `guide`
  (**Sayfa rehberi**) and `tour` (**Tanıtımı başlat**) panels.
  The backend and frontend check target access by role and area.
  Navigation is strictly click-only: the user must select the **"Beni oraya götür"**
  button to open its target (`executed: False`). Production area switching
  (`Piston` ↔ `Çubuk Filtre`) is never automatic; when a user asks for a feature in
  the other area, Ravi states the active area, reminds them to verify their workspace
  save status, and offers the manual **Sol panel → Üretim alanı** (`production-area`)
  target. When a control or section only appears conditionally (such as recovery
  actions on error/conflict in **Plan çalışma alanı**, **Başlangıç stoklarını
  uzlaştır** when opening-stock data is loaded, or **Otomatik planla karşılaştır**
  under **Planlama → Planlama araçları** only when a saved automatic-plan snapshot
  exists, manual edits were made, and `Değişiklik var` (`dirty`) is inactive),
  Ravi names the host screen and button, explicitly states the condition under
  which it becomes visible, and offers the navigation button to the host
  screen/card. All chat tools are read-only. If the provider emits raw DSML
  tool-call markup in text, `service.py` parses and executes valid invocations and
  strips DSML tags before sending `done`.

See the [screen context](https://github.com/tahinETH/planning-automation-frontend/blob/staging/features/ravi/context.tsx),
[tool definitions](../app/ravi/tools.py) and
[frontend navigation targets](https://github.com/tahinETH/planning-automation-frontend/blob/staging/features/ravi/protocol.ts).

## Conversations

**Konuşmalar** opens the history. **Yeni konuşma** starts a separate chat.
The chat header and message controls also include **Durdur** (stops an in-flight
stream without saving an incomplete answer), **Geniş görünüm** (toggles a wider
panel layout), **Önceki ekrana dön** (returns to the previous screen after
clicking a navigation card), and **Detaylı açıkla** (requests a fuller breakdown
of a brief answer).
The browser stores text, drafts and registered action IDs in localStorage
under the authenticated user ID. The service receives only the selected chat's
recent history and fresh screen context. The request history is limited to
20 messages and 24,000 characters. Local history is limited to 20 chats,
100 messages and 50,000 message characters per chat. Clearing the browser's
site data removes that history.

The chat renders Markdown text and tables. Navigation uses app buttons.
The API supplies source references for verification outside the chat UI.
See [conversation storage](https://github.com/tahinETH/planning-automation-frontend/blob/staging/features/ravi/conversations.ts) and
[Markdown rendering](https://github.com/tahinETH/planning-automation-frontend/blob/staging/features/ravi/RaviMarkdown.tsx).

## Maintenance and verification

1. Read the [backend workspace rules](../AGENTS.md). Verify the changed code and its
   callers against the affected topic. Update that topic in place. Preserve its
   stable ID and cite the implementing files and symbols. Add exact screen or
   Excel labels to `userSources`.
2. Register new screen state with `useRaviScreenContext`. For a new navigation
   target, update both registries and use a stable focus ID when the target
   needs one. Verify access for the applicable role and production area.
3. Review the topic text. From the combined workspace root, with both
   repositories checked out, regenerate and check the bundle.

   ```sh
   python3 scripts/build_ravi_map.py --write
   python3 scripts/build_ravi_map.py --check
   ```

   The builder checks references and detects source or topic drift. Review the
   meaning of the explanation against the code separately. Keep credentials,
   databases, uploads and private replay data outside the bundle.
4. Run the affected regression checks, including the frontend and backend checks
   required by the workspace rules. Before release, run
   `python3 scripts/verify_planning_reliability.py`. Use a signed-in session
   and a configured provider to validate live answers and deployed streaming.
   Mocked tests cover app behavior and tool contracts.

Update the relevant section of this guide in place when setup, architecture or
maintenance changes. Keep approved decisions in the combined workspace decision log (`DECISIONS.md`).

## Personal draft sidebar

Open **Kişisel taslak → Kademeli planlama** while stages remain. The sidebar
shows the last planned process and the next process. **Sonraki prosesi planla**
and **Tüm prosesi planla** use the existing worker and open the first new Gantt
tab. Calculation and save status are shown separately.

**Ortak plana dön** is below **Ortak plan yayını** or **Yöneticiyle paylaş**.
The button waits for the calculation and save. If the shared plan read fails,
the personal draft stays open. **Senaryolar → Planlarım → Yükle** can reopen the
saved draft after a successful return.

## Local production refresh

The loopback runner accepts `--production-sync`. It reads the backend's
`PRODUCTION_API_URL` and `PRODUCTION_SYNC_TOKEN` from its environment or local
configuration. The token stays in the backend. In the local test administrator
session, **Ortak plan → Diğer işlemler → Prod’dan güncelle** opens the same
review as staging and labels the destination **yerel kopya**. An empty copy may
take its first reviewed snapshot. The current deployed source must serve the
selected area. The preview and conflict checks run before the local write.

## Çubuk Filtre review and deadlines

**Seçenekleri karşılaştır** includes **Standart planlama**. All four rows use
the complete route for deadline coverage, including the correct delivery wait.
**Aylık talep terminleri** shows the existing checkpoints for monthly demand.
**Gelecek haftadan** appears with a weekly customer source.

**Tavsiyeler ve uyarılar** includes **Hareketsiz şarjlar** and **Pasif atamada
bekleyen işler** in both production areas. If a downstream placement makes
good-piece coverage worse at a Çubuk Filtre deadline, **Termin uyarısı** appears
before apply. A saved Filter draft restores its scenario name on reload.

## Çubuk Filtre shop-floor work and calendars

**Beklemeyi tamamla** for external processing releases the open lot to its next
queue at confirmation time. Prior actual work and the lot quantity stay recorded.
**Adedi düzenle** shows the count time and the calculated finish for a current
downstream job. The observation uses Türkiye time.

**Kalan üretimi iptal et** is available on eligible single Torna jobs and
protected remainders. **Üretim iptalleri** and **İptal sonrası inceleme** show
the selected area's records. In monthly Filter demand, the review holds the
expected good-piece loss while the production record stores physical pieces.
Shared charge portions are outside this flow.

**Takvim** shows the CF-BEKLEME, CF-KALITE and CF-DEMAND normal shifts.
A planner can filter their records. An administrator can add a dated holiday shift
in **Ortak plan**.

## Çubuk Filtre Batch 5

**Prod’dan güncelle** keeps the monthly delivery baselines in the
**Siparişler** group. **Tam yedek (Parametreler ve Ayarlar)** supports both
areas for administrators. Visible Filter sheets show the stock inputs,
calendar shifts and product settings. The hidden payload is the restore
source. **Senaryolar → Seçilenleri indir** uses authorized saved records
and gives Filter all eight process sheets.

**Günlük Sevkiyat Planı yükle** and **Üretim talebini yükle** (Piston retains **Müşteri Excel’ini yükle**) are separate
controls in Filter. The selected source is applied after review. Ravi offers
area-specific suggestions and navigation. Both areas share feedback and app
updates. Plan and scenario data remain scoped to the selected area.

## Personal draft WIP moves, over-planned completions & bulk reset (2026-11-26)

- In **Kişisel taslak**, only currently running downstream jobs (`Mevcut üretim`) stay locked to shared production; queued WIP (`Yarı mamül`) machine transfers, queue edits and automatic resets persist through save, reload and publication.
- **Siparişler → İçe / dışa aktar → Teslimat planını indir** also works in **Kişisel taslak** via server-verified composition of the saved draft with shared live facts (`Kişisel taslak` badge and `Taslak` filename).
- **Fiili tamamlanan adet** on Torna and downstream completion flows can exceed planned/available quantity; any quantity different from planned/available asks for explicit **Evet / Hayır** confirmation.
- **Tüm prosesleri otomatik plana döndür** (in downstream **Planlama** tabs and **Tezgahlar → Tezgah işlemleri**) clears manual overrides across all downstream processes in one undoable step without touching Torna or active running jobs.

## CPM Piston Data Automation (Waves 1 & 2, 2026-11-30)

- **Shared precedence & visibility (`CpmFieldProvenance`)**: Across Wave 1 (`Hammadde Bilgileri`, `Stoklar`) and Wave 2 (`Tezgahlar` current Torna `Kalan`, `Yarı mamül`), a mid-shift manual entry remains authoritative while `manualEditedAt >= cpmCapturedAt` (`Manuel`). When a newer CPM snapshot arrives (`cpmCapturedAt > manualEditedAt`), the live value automatically updates (`CPM Otomatik`) and retains `previousManualEntry` inline (`Önceki manuel giriş` / `Önceki manuel ek` / `Önceki manuel konum`).
- **Wave 1 (`RawMaterials`, `Stoklar`, `Parametreler`)**:
  - `Hammadde Bilgileri` auto-syncs `141-Hammadde + 320-Piston` (`totalAvailableKg`) in `Ortak plan` for admins (`250-Hcap` and `960-Fason` stay informational).
  - MAIN-336. The Piston collector reads active template KG cards even if a Piston recipe is absent. It sends kg inputs in `rawMaterials`. It sends all codes with a nonzero balance in 141 or 320 in `warehouseStocks`. Only the latter carries the full set of native units. Use `Tüm ambar stokları` to inspect those balances. An older sender can omit the list. Treat it as unavailable. Only the existing material sync can change planning kg.
  - The standalone LAN script is `scripts/cpm_piston_collector.py`. Install the compatible schema and reader before enabling the new payload on the LAN. Check the area, import time and both depot quantities on the first accepted snapshot. Keep the prior collector for rollback. Do not upload a partial diagnostic snapshot to the shared server.
  - `Stoklar → CPM’den Stok Eşitle` opens `CPM Stok Mutabakatı`, computing `max(0, cpmStageQty - activeWipInGroup)` so active WIP pieces are never double-counted; `145` and `800` remain excluded, and `196[''] GKM Bitti` is offered only as an unchecked-by-default opt-in for `warehouse` opening stock.
  - `Parametreler → Yeni Tip Ekle` adds `CPM’den Otomatik Doldur`, and `CPM Parametre Eşitleme` diffs BOM weights, routes, and machine names while keeping cycle-rate checkboxes unchecked by default, keeping missing-CPM rows such as `R0027199`, and routing any `Pasif` deactivation through `ParameterDeactivationDialog`.
- **Wave 2 (`Tezgahlar` Turning & `Yarı mamül` WIP Sync)**:
  - In `Ortak plan`, `MachinesView` automatically syncs continuing active Torna `Kalan` quantities via `syncCpmTurningProgress` (never gated by `planEditBlock`, which only guards `manualBatches` queue edits) while leaving completions and unique `320-` `URETIMNO` bindings as user-confirmed actions inside `CPM Torna Bildirimleri`.
  - `Proses Planlama → Yarı mamül` (and `CPM Test → İş Emri Proses Takibi`) hosts `CPM Yarı Mamül Senkron Kutusu`, stepping eligible `320-` WIP lots atomically via `syncCpmWipLots` with optional `CPM ıskartasını düş` scrap handling and strict `WIP-SAFE` exclusions.

## CPM Çubuk Filtre Parity (Wave 3, 2026-12-01)

- **Area Isolation & Endpoint Parity (`SUPPORTED_CPM_AREAS`, `GET /api/cpm/latest`, `cpm` target)**:
  - Collector (`--areas torna,cubuk-filtre`) and SQLite store (`cpm_collector_heartbeats` PK `(collector_id, area)`) isolate `torna` and `cubuk-filtre` (`230-`) snapshots, heartbeats, and refresh requests; navigation target `"cpm"` is enabled in both production areas.
- **Wave 3 Çubuk Filtre Automation & Safeguards**:
  - `Hammadde Bilgileri` auto-syncs `141-Hammadde + 230-Çubuk Filtre` (`totalAvailableKg`) in `Ortak plan` for admins (`250-Hcap` and `960-Fason` informational), keeping `cpmCapturedAt > manualEditedAt` precedence and visible `previousManualEntry`.
  - `Stoklar → CPM Fiziksel Stokla Uzlaştır` reconciles `form-front`, `mill-front`, and `visual-front` via `max(0, cpmStageQty - activeWipInGroup)` while excluding `145` & `800` and gating `Tamamlanan GK/FK (230/196)` behind an unchecked-by-default opt-in checkbox.
  - `Tezgahlar` auto-syncs continuing single-machine `230-` jobs and offers 1:1 `230-` matches & `Tamamlanan Torna İşleri`. For shared-charge channels (`L-01`/`L-02`), mid-job `Kalan` updates run only when per-machine `turningMachineOutputs` (`URTRKO` grouped by `KAYNAKKOD`) exist; once CPM confirms Torna completed (`16,000` / `opStatus >= 20` / downstream active), `syncCpmSharedChargeCompletions` auto-closes all open channels, consolidates a single archive + WIP lot 1:1, and logs structured `planned vs actual` variances (`planningEvents[].cpmVariance`, rendered in `CPM Ortak Şarj Tamamlanmaları & Plan–Gerçek Farkları`). `detectCpmTurningSync` / `previewCpmWipSync` also tolerate null `machine.currentJob`.
  - `Yarı mamül → CPM Yarı Mamül Senkron Kutusu` holds shared-charge WIP lots until sibling Torna work finishes (and auto-unblocks once CPM shared-charge completion consolidates the `16,000` WIP lot), and gates `process-buffer` (`960-Fason` `120` Isıl İşlem / `130` Fosfat) behind confirmed `120`/`130` completion or downstream `101`/`111`/`290`/`291`/`292` output.

## CPM Phase 1 Pilot Scope (All Piston Torna + `C-01`/`C-10`/`C-13` Pilot Badges + `Stoklar` & `Hammadde`, 2026-12-03)

- **Shipped runtime scope (`frontend/lib/cpm-pilot-scope.ts`, `backend/app/cpm/config.py:validate_cpm_pilot_command`)**:
  - **Torna (`Tezgahlar`, Piston)**: Auto-sync (`syncCpmTurningProgress`), completion candidates (`Tamamlamayı İncele`), and `320-` work-order bindings (`İş Emrini Bağla`) are enabled across **all Piston Torna machines** (`turningMachineIdsByArea.torna = null`), while **`C-01`, `C-10`, and `C-13`** carry the highlighted `CPM Pilot` / `Pilot` focus badges (`isCpmTurningMachineHighlightedPilot`). Strict 3-machine gating remains available via `CPM_PILOT_MODE=phase-1-strict` / `CPM_PHASE1_STRICT_PILOT_SCOPE`.
  - **`CPM Test` (`CpmComparisonView`)**: Retains full read-only visibility across all 17 Piston machines (displaying `Pilot` badges on `C-01`, `C-10`, `C-13`), all WIP stages, and `Çubuk Filtre (230-)`.
  - **Stocks (`Stoklar` & `Hammadde Bilgileri`, Piston)**: Enabled (`CPM Fiziksel Stokla Uzlaştır` and `141 + 320` auto-sync).
  - **Paused in Phase 1**: Downstream `Yarı mamül` WIP sync (`syncCpmWipLots`) and all `Çubuk Filtre` write-actions are paused in both the UI and `POST /api/production/commands` (`CPM_PILOT_MODE=phase-1` default).
  - **Collector transport (`backend/scripts/cpm_piston_collector.py`, `backend/app/cpm/routes.py`)**: Snapshot uploads use `Content-Encoding: gzip` (32 MiB decompressed cap) to avoid write timeouts on multi-MB `cubuk-filtre` payloads, and successful queue flushes clear stale heartbeat `lastError` state.

## Meeting 2026-12-11 — CPM Operational Hardening, `145H` Auto-Delivery & Çubuk Filtre `Üretim İhtiyaç` Rollover

- **Collector extensions (`backend/scripts/cpm_piston_collector.py`, `backend/app/cpm/models.py`, `frontend/lib/cpm.ts`):**
  - Collects per-machine `URTRKO` + `URTRKH` outputs across downstream `040` / `060` / `290` (`machineOutputs`), Piston `145` / `145H` warehouse transfer totals (`warehouseTransferredQty`, `warehouseLastTransferAt`), and active non-Piston work orders running on Piston lathes (`nonPistonMachineActivities`).
- **Piston Torna (`cpm-turning-sync.ts`, `MachinesView.tsx`, `CpmTurningSyncPanel.tsx`):**
  - Passive machines (`!machine.active || shiftFactor <= 0`) never resurrect historical work orders (`reopen-job`, `resume-interrupted`, `partial-switch`), while recent active `320-` outputs emit `passiveMachineAlerts` (`Pasif tezgahta CPM üretimi algılandı` + **Tezgahı aktife al**).
  - Active non-Piston / project jobs (`C-13`, `C-14`, `nonPistonAlerts`) block fabricated elapsed progress (`Kalan` remains full target) and suppress automatic queue promotion when the current Piston job closes, offering **Tezgahı pasife al**.
  - Unlinked `planned` queue items match oldest-first to unstarted `320-` open work orders (`detectOpenCpmWorkOrdersForQueue` + **CPM’den Açık İş Emirlerini Yükle** dispatching atomic `bind-work-order` actions in `Ortak plan` or batch `saveBatchWorkOrders` in `Kişisel taslak`, plus **İş Emri Olmayanlar Özeti** and queue search).
  - Global CPM visibility lives in the header button/drawer (**CPM Bildirimleri & Durumlar**), while machine-level alerts remain strictly scoped to the selected lathe (`scope="machine"`), and Torna/Downstream **Üretim geçmişi** merges good + scrap into a single row with a crimson `.cpm-badge.danger` **Iskarta: X adet** badge.
- **Downstream & `145H` auto-delivery (`cpm-downstream-machine-sync.ts`, `cpm-wip-sync.ts`, `wip-ledger.ts`):**
  - Downstream auto-completion (`B-01-S1 → B-01-S2` `975/1.000`, `D-02 → D-01`, passive `V-06 → V-01`, `V-02 + V-06` pool `921/950`) clamps off-shift start timestamps safely, aligns **CPM Kalan** (`target - good - scrap`), and closes partial tolerance shortfalls cleanly via `scrapWipQuantity` / `remainderAction="scrap"` without leaving open phantom remainder lots.
  - Automatic Piston delivery requires dated 145H document lines. Each partial line applies once. Keep excess receipts for review. Only route progression retains the 70% threshold. See the 14 December rules in the planning algorithms guide.
- **Çubuk Filtre `Üretim İhtiyaç` & 2026→2027 Rollover (`MonthlyDemandPanel.tsx`, `OrdersView.tsx`, `PlanRunDialog.tsx`, `filter_monthly_import.py`, `filter_monthly_state.py`, `filter-monthly-demand.ts`, `database.py`, `plan-run.ts`):**
  - **Siparişler → Üretim İhtiyaç** defaults preview rows to fresh Excel values, parses yearless / multi-year headers (e.g. `2026 Aralık` → `2027 Ocak`), supports cross-year rollover horizons (`year → year + 1`, ≤ 12 months), persists deliveries across both `year` and `year + 1`, and unlocks **Teslimatları Manuel Gir** (`manualDeliveryMode`, defaulting ON with custom pill toggle) so **Teslimat kesim tarihi** and all visible months' **Tamamlanan teslimat** remain editable.

## MAIN-224 — LAN collector evidence

The Piston capture adds optional 145H document lines and raw scrap values to the authenticated CPM snapshot. Compare operation scrap with the sum of detail rows. Do not add the two. The CPM comparison separates operation and detail scrap. The turning to drilling gap is informational. Only validated inbound documents can confirm a Piston delivery. Missing fields can mean an older collector. A successful empty read is distinct from an unavailable source.
