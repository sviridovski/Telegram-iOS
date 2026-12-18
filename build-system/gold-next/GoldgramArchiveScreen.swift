// Goldgram #80: account-scoped named channel/discussion archive.
import Foundation
import UIKit
import UniformTypeIdentifiers
import tgapiC

// Mirror the tiny, versioned diagnostic record without linking the app-only
// archive UI into TelegramCore. Extra fields in the plist are ignored.
// #115: mirror content-free foreground state trace from TelegramCore.
private struct GoldgramForegroundSyncRow: Decodable {
    let at: Double
    let stage: String
    let rawNetwork: String?
    let stateManagerUpdating: Bool?
    let mtprotoFlags: Int32?
}

// #118: separate 10-second live samples from "last transition" history.
private struct GoldgramForegroundUISample: Decodable {
    let at: Double
    let rawNetwork: String
    let accountNetwork: String
    let stateManagerUpdating: Bool
    let mtprotoFlags: Int32
    let titleInputNetwork: String
    let titleActivity: Bool
    let titleUpdating: Bool
}

private struct GoldgramBackgroundRunReport: Decodable {
    let token: String?
    let startedAt: Double
    let endedAt: Double?
    let accountId: Int64?
    let outcome: String
    let targets: Int
    let requests: Int
    let completed: Int
    let difference: Int
    let empty: Int
    let tooLong: Int
    let unavailable: Int
    let returnedNew: Int
    let returnedEdits: Int
    let originalsQueued: Int
    // #120: optional typed tooLong snapshot counters; earlier records decode.
    let tooLongSnapshotMessages: Int?
    let tooLongWithEditMarker: Int?
    let tooLongWithoutEditMarker: Int?
    let tooLongOriginalsQueued: Int?
    // Optional fields decode #108-109 snapshots with no stage information.
    let phase: String?
    let phaseAt: Double?
    let storedPinned: Int?
    let rejectedPeer: Int?
    let rejectedLink: Int?
    let rejectedGroup: Int?
    let rejectedAccess: Int?
    // #113 optional network/RPC fields; absent in archived #108-112 samples.
    let networkStatus: String?
    let networkTransitions: Int?
    let firstOnlineAt: Double?
    let rpcAttempts: Int?
    let rpcErrors: Int?
    let lastRpcError: String?
    let rpcResponseAt: Double?
    let rpcFinal: Bool?
    let rpcPts: Int32?
    let rpcTimeout: Int32?
    // #114 optional fields; older stored BG entries still decode.
    let leaseActivatedAt: Double?
    let serviceMasterMode: String?
    let serviceMasterAt: Double?
    let serviceMasterTransitions: Int?
    let postboxMaster: Bool?
    let postboxMasterAt: Double?
    let postboxMasterTransitions: Int?
    let networkAllowed: Bool?
    let networkAllowedAt: Double?
    let networkAllowedTransitions: Int?
    let firstConnectingAt: Double?
    let rpcEnqueuedAt: Double?
    let rpcBudgetRemaining: Double?
    // #123: recorded callback time is not guaranteed active BG duration.
    let leaseReleasedAt: Double?
    let reconciledAt: Double?
    let lateEventsIgnored: Int?
    // #127 optional experimental history counts for old plist compatibility.
    let labHistoryStarted: Int?
    let labHistoryCompleted: Int?
    // #126: optional in-window transport checkpoints.
    let transportFlags: Int32?
    let firstTransportConnectedAt: Double?
    let rpcServiceAddedAt: Double?
    let rpcAcknowledgedAt: Double?
    let rpcServiceRemovedAt: Double?
}

// #129: local plist mirror (archive UI is not linked into TelegramCore).
// Strictly content-free: no coordinates, peer IDs, message texts or tokens.
private struct GoldgramLocationLabReportRow: Decodable {
    // App-generated UUID only; used for local SQL linkage, never printed.
    let token: String
    let at: Double
    let source: String
    let appState: String
    let decision: String
    let stage: String
    let finalReason: String?
    let endedAt: Double?
    let accountReady: Bool
    let targets: Int
    let rpcStarted: Int
    let rpcCompleted: Int
    let rpcServiceAdded: Int
    let rpcAcknowledged: Int
    let apiDifference: Int
    let apiEmpty: Int
    let apiTooLong: Int
    let apiUnavailable: Int
    let apiErrors: Int
    let newMessages: Int
    let edits: Int
    let originalsQueued: Int
    let historyStarted: Int
    let historyResponses: Int
    let historyMessages: Int
    let historyFailed: Int
    let historyQueued: Int
    let historySkippedEdited: Int?
    let historySkippedEmpty: Int?
    let historyWrongPeer: Int?
    let historyNotConverted: Int?
    let historyWriterRejected: Int?
    let historySkippedKnown: Int?
    let writerFlushConfirmed: Bool?
    let lateCallbacksIgnored: Int
}

// Scoped, per-screen snapshot of the native theme. Gold keeps original UIKit defaults.
private struct GoldgramArchiveAppearance {
    private let colors: [String: UIColor]
    init() {
        var palette: [String: UIColor] = [:]
        for role in ["background", "surface", "text", "secondary", "separator", "accent", "danger", "success"] {
            if let color = goldgramArchiveThemeColor(role) as? UIColor { palette[role] = color }
        }
        colors = palette
    }
    var enabled: Bool { colors["background"] != nil }
    func color(_ role: String, _ fallback: UIColor) -> UIColor { colors[role] ?? fallback }
    func apply(_ controller: UIViewController) {
        guard enabled else { return }
        controller.overrideUserInterfaceStyle = .dark
        controller.view.backgroundColor = color("background", .systemBackground)
        controller.view.tintColor = color("accent", .label)
        let bar = UINavigationBarAppearance()
        bar.configureWithOpaqueBackground()
        bar.backgroundColor = color("background", .systemBackground)
        bar.titleTextAttributes = [.foregroundColor: color("text", .label)]
        bar.largeTitleTextAttributes = bar.titleTextAttributes
        bar.shadowColor = color("separator", .separator)
        controller.navigationItem.standardAppearance = bar
        controller.navigationItem.scrollEdgeAppearance = bar
        controller.navigationItem.compactAppearance = bar
        controller.navigationItem.rightBarButtonItems?.forEach { $0.tintColor = color("accent", .label) }
        controller.navigationItem.leftBarButtonItems?.forEach { $0.tintColor = color("accent", .label) }
    }
    func applyTable(_ controller: UITableViewController) {
        guard enabled else { return }
        apply(controller)
        controller.tableView.backgroundColor = color("background", .systemGroupedBackground)
        controller.tableView.separatorColor = color("separator", .separator)
    }
    func applyCell(_ cell: UITableViewCell) {
        guard enabled else { return }
        cell.backgroundColor = color("surface", .secondarySystemGroupedBackground)
        cell.textLabel?.textColor = color("text", .label)
        cell.detailTextLabel?.textColor = color("secondary", .secondaryLabel)
        cell.tintColor = color("accent", .label)
        cell.imageView?.tintColor = color("accent", .label)
        let selected = UIView()
        selected.backgroundColor = color("separator", .separator)
        cell.selectedBackgroundView = selected
    }
    func icon(_ symbol: String, on cell: UITableViewCell, role: String = "accent") {
        guard enabled else { return }
        cell.imageView?.image = UIImage(systemName: symbol, withConfiguration: UIImage.SymbolConfiguration(pointSize: 20, weight: .regular))
        cell.imageView?.tintColor = color(role, .label)
    }
}

@objc(GoldgramArchiveScreen)
public final class GoldgramArchiveScreen: UITableViewController, UIDocumentPickerDelegate, UISearchBarDelegate {
    private let category: Int
    // nil = dialog index; non-nil = one conversation or a verified channel pair.
    private let sources: [[String: Any]]?
    private let displayName: String?
    private let isLocalSearch: Bool
    private lazy var archiveSearchBar = UISearchBar()
    private lazy var archiveSearchType = UISegmentedControl(items: ["Все", "Изменённые", "Удалённые"])
    private lazy var archiveSearchPeriod = UISegmentedControl(items: ["Любая дата", "Сегодня", "7 дней", "30 дней"])
    private lazy var archiveSearchScope = UISegmentedControl(items: ["Этот диалог", "Весь архив"])
    private lazy var archiveAuthorButton = UIButton(type: .system)
    private var archiveSearchSubmitted = false
    private var archiveSearchNeedle = ""
    private var archiveSearchSince: Int64 = 0
    private var archiveSearchOffset = 0
    private var archiveSearchAuthor: (kind: Int32, id: Int64, name: String)?
    private var boundAccount: Int64?
    private var items: [[String: Any]] = [] // raw rows: pagination offsets never use grouped count
    private var displayItems: [[String: Any]] = []
    private var hasMore = false
    private var inFlight = false
    private var hasLoadedAdditionalPage = false
    private var pendingLiveRefresh = false
    private lazy var archiveAppearance = GoldgramArchiveAppearance()
    private var generation = 0
    private var openingMessage = false
    private var preserveListOnNextAppearance = false
    // #224: coalesce consecutive Live commits into one visible archive refresh.
    // The work item never queries SQLite on the UI thread.
    private var liveRefreshWork: DispatchWorkItem?
    private var status = "Загрузка истории…"
    // #242: UI-only filter; raw rows/pagination remain intact.
    private var channelDisplayFilter = 0
    // Folder summaries contain NO message text. Retain only a bounded first
    // page per account/category so repeated navigation has a zero-I/O first
    // paint. NSCache releases the snapshot under memory pressure.
    private static let fastFolderCache: NSCache<NSString, NSArray> = {
        let cache = NSCache<NSString, NSArray>()
        cache.countLimit = 12
        return cache
    }()
    private func folderCacheKey(_ account: Int64) -> NSString {
        "\(account):\(category)" as NSString
    }
    private func restoreFolderSnapshot(account: Int64) {
        guard sources == nil, items.isEmpty,
              let cached = Self.fastFolderCache.object(forKey: folderCacheKey(account))
                as? [[String: Any]], !cached.isEmpty else { return }
        boundAccount = account
        items = cached
        hasMore = cached.count == 30
        rebuildDisplayItems()
        tableView.reloadData()
    }

    private let dateFormatter: DateFormatter = {
        let formatter = DateFormatter()
        formatter.dateStyle = .short
        formatter.timeStyle = .medium
        return formatter
    }()

    @objc(initWithCategory:)
    public convenience init(category: Int) {
        self.init(category: category, sources: nil, displayName: nil)
    }

    private init(category: Int, sources: [[String: Any]]?, displayName: String?, isLocalSearch: Bool = false) {
        self.category = category
        self.sources = sources
        self.displayName = displayName
        self.isLocalSearch = isLocalSearch
        super.init(style: .insetGrouped)
    }

    required init?(coder: NSCoder) { return nil }

    deinit {
        liveRefreshWork?.cancel()
        NotificationCenter.default.removeObserver(self)
    }

    // #137: -1 means enabled until explicitly stopped. Legacy positive
    // deadlines are honored so an already-running timed session is not lost.
    private static func locationLabIsActive(_ defaults: UserDefaults) -> Bool {
        let until = defaults.double(forKey: "GoldgramLocationLabUntilV1")
        return until == -1.0 || until > Date().timeIntervalSince1970
    }

    private static let diagnosticCountPrefix = "GoldgramDiagnosticCountsV1."
    private static let foregroundTracePrefix = "GoldgramForegroundSyncEventsV1."
    private static let foregroundUISamplePrefix = "GoldgramForegroundUISnapshotV1."
    private static let diagnosticSincePrefix = "GoldgramDiagnosticSinceV1."
    private static let tracePrefix = "GoldgramDiagnosticTraceRowsV2."
    private static let traceScopePrefix = "GoldgramDiagnosticTraceScopeV2."
    private static let traceActivePrefix = "GoldgramDiagnosticTraceActiveV2."

    private static func tracePeer(_ item: [String: Any]) -> String? {
        guard let kind = (item["peerKind"] as? NSNumber)?.intValue,
              let peer = (item["peerId"] as? NSNumber)?.int64Value, peer > 0 else { return nil }
        let ns = kind == 0 ? "u" : kind == 1 ? "g" : "c"
        return "\(ns):\(peer)"
    }

    @objc private func showProcessDiagnostics() {
        let defaults = UserDefaults.standard
        let history = defaults.array(forKey: "GoldgramProcessHistoryV1") as? [[String: Any]] ?? []
        var sections: [String] = []
        for run in history.reversed() {
            guard let start = run["start"] as? Date else { continue }
            let next = run["nextStart"] as? Date
            let pid = run["pid"] as? Int ?? 0
            var lines = ["PID \(pid) · \(dateFormatter.string(from: start)) · сборка \(run["build"] as? String ?? "?")"]
            if let os = run["os"] as? String { lines.append(os) }
            let events = run["events"] as? [[String: Any]] ?? []
            if let next, let last = events.last?["time"] as? Date {
                lines.append("Последняя запись \(dateFormatter.string(from: last)), следующий запуск \(dateFormatter.string(from: next)). Причина завершения по смене PID неизвестна.")
            }
            if let peak = run["peakSampleMiB"] as? Int { lines.append("Наибольший замер памяти: \(peak) МиБ") }
            let data = run["refreshSnapshot"] as? Data ?? (next == nil ? defaults.data(forKey: "GoldgramBackgroundRefreshRunsV1") : nil)
            if let data, let polls = try? PropertyListDecoder().decode([GoldgramBackgroundRunReport].self, from: data) {
                let tokens = run["refreshTokens"] as? [String]
                for poll in polls.reversed() {
                    if let tokens {
                        guard let token = poll.token, tokens.contains(token) else { continue }
                    } else {
                        guard let next, poll.startedAt >= start.timeIntervalSince1970, poll.startedAt < next.timeIntervalSince1970 else { continue }
                    }
                    let time = dateFormatter.string(from: Date(timeIntervalSince1970: poll.startedAt))
                    lines.append("Опрос \(time) · \(poll.outcome) · последний этап: \(poll.phase ?? "не записан")")
                    lines.append("Сеть: \(poll.networkStatus ?? "?") · целей \(poll.targets), запросов \(poll.requests), завершено \(poll.completed), в очередь оригиналов \(poll.originalsQueued)")
                }
            }
            for e in events {
                if let t = e["time"] as? Date, let event = e["event"] as? String { lines.append("\(dateFormatter.string(from: t))  \(event)") }
            }
            sections.append(lines.joined(separator: "\n"))
        }
        for row in (defaults.array(forKey: "GoldgramExitIntervalsV1") as? [[String: Any]] ?? []).reversed() {
            if let start = row["start"] as? Date, let end = row["end"] as? Date, let summary = row["summary"] as? String {
                sections.append("MetricKit за период \(dateFormatter.string(from: start)) — \(dateFormatter.string(from: end))\n\(summary)")
            }
        }
        let report = sections.isEmpty ? "Пока нет записей" : sections.joined(separator: "\n\n")
        let controller = UIViewController()
        controller.title = "Выгрузки"
        let view = UITextView()
        view.isEditable = false
        view.font = .preferredFont(forTextStyle: .body)
        view.text = report
        controller.view = view
        controller.navigationItem.rightBarButtonItem = UIBarButtonItem(title: "Скопировать", style: .plain, target: self, action: #selector(copyProcessDiagnostics))
        navigationController?.pushViewController(controller, animated: true)
    }

    @objc private func copyProcessDiagnostics() {
        if let report = navigationController?.topViewController?.view as? UITextView {
            UIPasteboard.general.string = report.text
        }
    }

    @objc private func captureDiagnosticMenu() {
        guard let account = GoldgramArchiveReader.activeAccountId()?.int64Value, account > 0 else { return }
        let defaults = UserDefaults.standard
        let sinceKey = Self.diagnosticSincePrefix + String(account)
        let running = defaults.object(forKey: sinceKey) != nil
        let menu = UIAlertController(title: "Тест захвата Goldgram",
                                     message: "Только счётчики этапов и состояние SQLite. Без текстов, имён и ID сообщений.",
                                     preferredStyle: .actionSheet)
        menu.addAction(UIAlertAction(title: "Состояние проверки удалений", style: .default) { _ in
            let row = defaults.dictionary(forKey: "GoldgramDeletionScanProgressV1." + String(account)) ?? [:]
            let labels = ["local_selection": "выбор сохранённых сообщений", "no_candidates": "нет доступной пачки",
                "rpc_requested": "запрос отправлен", "rpc_failed": "ошибка запроса",
                "await_apply": "ответ получен, ожидание Postbox", "applying": "обработка ответа",
                "completed": "пачка проверена", "access_unconfirmed": "доступ не подтверждён",
                "cancelled_or_deadline": "проверка отменена или истекло время"]
            let phase = labels[row["phase"] as? String ?? ""] ?? "проверка ещё не запускалась"
            let formatter = DateFormatter()
            formatter.dateStyle = .short
            formatter.timeStyle = .medium
            let last = (row["lastSuccessAt"] as? NSNumber).map {
                formatter.string(from: Date(timeIntervalSince1970: $0.doubleValue))
            } ?? "нет"
            let report = "Автоматический обход временно отключён после вылетов №182.\n\nПоследний этап: \(phase)\nПоследняя успешная пачка: \(last)\nПачек проверено: \((row["batches"] as? NSNumber)?.int64Value ?? 0)\nПроверок сообщений: \((row["checked"] as? NSNumber)?.int64Value ?? 0)\nПередано в архив: \((row["retained"] as? NSNumber)?.int64Value ?? 0)\nПачек без подтверждённого доступа: \((row["unavailable"] as? NSNumber)?.int64Value ?? 0)\n\nСчётчики могут включать повторные проверки. Успешная пачка не означает завершение всего обхода."
            let alert = UIAlertController(title: "Проверка удалений", message: report, preferredStyle: .alert)
            alert.addAction(UIAlertAction(title: "Скопировать", style: .default) { _ in UIPasteboard.general.string = report })
            alert.addAction(UIAlertAction(title: "Закрыть", style: .cancel))
            self.present(alert, animated: true)
        })
        menu.addAction(UIAlertAction(title: "Журнал запусков", style: .default) { _ in
            let history = defaults.array(forKey: "GoldgramProcessHistoryV1") as? [[String: Any]] ?? []
            let formatter = DateFormatter()
            formatter.dateFormat = "dd.MM HH:mm:ss"
            var sections: [String] = []
            for (index, run) in history.reversed().enumerated() {
                guard let start = run["start"] as? Date else { continue }
                let label = index == 0 ? "Текущий запуск" : "Прошлый запуск"
                let pid = run["pid"] as? Int ?? 0
                let build = run["build"] as? String ?? "?"
                var lines = ["\(label) · \(formatter.string(from: start)) · PID \(pid) · сборка \(build)"]
                if let os = run["os"] as? String { lines.append("ОС: \(os)") }
                for entry in run["events"] as? [[String: Any]] ?? [] {
                    if let date = entry["time"] as? Date, let event = entry["event"] as? String {
                        lines.append("\(formatter.string(from: date))  \(event)")
                    }
                }
                sections.append(lines.joined(separator: "\n"))
            }
            for interval in (defaults.array(forKey: "GoldgramExitIntervalsV1") as? [[String: Any]] ?? []).reversed() {
                guard let start = interval["start"] as? Date, let end = interval["end"] as? Date,
                      let summary = interval["summary"] as? String else { continue }
                sections.append("MetricKit · фоновые завершения за период \(formatter.string(from: start)) — \(formatter.string(from: end))\n\(summary)")
            }
            let report = sections.joined(separator: "\n\n")
            let alert = UIAlertController(title: "Журнал запусков", message: report.isEmpty ? "Пока нет записей" : report, preferredStyle: .alert)
            alert.addAction(UIAlertAction(title: "Скопировать", style: .default) { _ in UIPasteboard.general.string = report })
            alert.addAction(UIAlertAction(title: "Закрыть", style: .cancel))
            self.present(alert, animated: true)
        })
        menu.addAction(UIAlertAction(title: "Текст уведомлений", style: .default) { _ in
            goldgramResolveNativeMetadata(["action": "push_previews", "accountId": NSNumber(value: account), "items": []]) { response in
                let result = response as NSDictionary
                guard result["status"] as? String == "ok" else { return }
                let rows = result["rows"] as? [String] ?? []
                let alert = UIAlertController(title: "Текст уведомлений · \(rows.count)",
                    message: rows.isEmpty ? "Пока нет сохранённых уведомлений" : rows.joined(separator: "\n\n"), preferredStyle: .alert)
                alert.addAction(UIAlertAction(title: "Закрыть", style: .cancel))
                alert.addAction(UIAlertAction(title: "Очистить тексты уведомлений", style: .destructive) { _ in
                    goldgramResolveNativeMetadata(["action": "clear_push_previews", "accountId": NSNumber(value: account), "items": []]) { _ in }
                })
                self.present(alert, animated: true)
            }
        })
        menu.addAction(UIAlertAction(title: "Начать новый тест", style: .default) { _ in
            defaults.set([String: Int](), forKey: Self.diagnosticCountPrefix + String(account))
            // #115 reset only diagnostic breadcrumbs, never the SQLite archive.
            defaults.removeObject(forKey: Self.foregroundTracePrefix + String(account))
            defaults.removeObject(forKey: Self.foregroundUISamplePrefix + String(account))
            defaults.set([[String: Any]](), forKey: Self.tracePrefix + String(account))
            let scoped = (self.sources ?? []).compactMap(Self.tracePeer)
            defaults.set(scoped, forKey: Self.traceScopePrefix + String(account))
            defaults.set(!scoped.isEmpty, forKey: Self.traceActivePrefix + String(account))
            if !scoped.isEmpty {
                goldgramResolveNativeMetadata([
                    "action": "notification_trace_start", "accountId": NSNumber(value: account),
                    "items": self.sources ?? []
                ]) { _ in }
            }
            defaults.set(Int64(Date().timeIntervalSince1970 * 1000), forKey: sinceKey)
            defaults.set(true, forKey: "GoldgramDiagnosticEnabledV1")
            // Reset source-specific attempts. Leave archived SQLite untouched.
            defaults.removeObject(forKey: "GoldgramLocationLabAttemptsV1")
            // A new control test WITHOUT a geo session must never inherit
            // the previous geo interval (the confusing #130 screenshot).
            if !Self.locationLabIsActive(defaults) {
                defaults.removeObject(forKey: "GoldgramLocationLabStartedAtV1")
                defaults.removeObject(forKey: "GoldgramLocationLabWindowEndV1")
            }
            let alert = UIAlertController(title: "Диагностика включена",
                message: self.sources == nil
                    ? "Для адресной диагностики выбери обсуждение в архиве и запусти «Тест» внутри. Второй аккаунт не нужен."
                    : "Теперь наблюдаем только этот канал и его группу обсуждения. Оставайся в другом чате, дождись нового комментария и его изменения; потом удерживай запись в архиве.",
                preferredStyle: .alert)
            alert.addAction(UIAlertAction(title: "Понятно", style: .default))
            self.present(alert, animated: true)
        })
        if running {
            menu.addAction(UIAlertAction(title: "Показать результат", style: .default) { _ in
                self.showCaptureDiagnosticReport(account: account,
                    since: defaults.object(forKey: sinceKey) as? NSNumber)
            })
        }
        if running {
            menu.addAction(UIAlertAction(title: "Остановить и удалить диагностику", style: .destructive) { _ in
                defaults.removeObject(forKey: sinceKey)
                defaults.removeObject(forKey: Self.diagnosticCountPrefix + String(account))
                defaults.removeObject(forKey: Self.foregroundTracePrefix + String(account))
                defaults.removeObject(forKey: Self.foregroundUISamplePrefix + String(account))
                defaults.removeObject(forKey: Self.tracePrefix + String(account))
                defaults.removeObject(forKey: Self.traceScopePrefix + String(account))
                defaults.removeObject(forKey: Self.traceActivePrefix + String(account))
                defaults.set(false, forKey: "GoldgramDiagnosticEnabledV1")
                goldgramResolveNativeMetadata([
                    "action": "notification_trace_stop", "accountId": NSNumber(value: account),
                    "items": self.sources ?? []
                ]) { _ in }
            })
        }
        // #127: reversible, account-local, OFF-by-default laboratory mode.
        let labKey = "GoldgramFullCaptureLabV1." + String(account)
        let labEnabled = defaults.bool(forKey: labKey)
        menu.addAction(UIAlertAction(
            title: labEnabled ? "Выключить Full Capture Lab №127" : "Включить Full Capture Lab №127",
            style: labEnabled ? .destructive : .default
        ) { _ in
            defaults.set(!labEnabled, forKey: labKey)
            let explanation = labEnabled
                ? "Лабораторный режим выключен. Архив SQLite сохранён. Обычные функции не изменены."
                : "Лабораторный режим включён: до 6 проверенных обсуждений в системном фоне опрашиваются одновременно, до 3 получают снимки текущей истории. Пока клиент открыт, каждые 10 секунд до 3 закреплённых обсуждений опрашиваются на свежие оригиналы. Повышенный расход батареи и трафика. При полной приостановке iOS код не выполняется. Оригинал, который не получен до изменения, не восстановить."
            let alert = UIAlertController(title: "Full Capture Lab №127",
                message: explanation, preferredStyle: .alert)
            alert.addAction(UIAlertAction(title: "Понятно", style: .default))
            self.present(alert, animated: true)
        })
        // #137: explicit manual location activity, actual sensor but NEVER
        // store/send coordinates. Independent of Full Capture Lab #127.
        let locationActive = Self.locationLabIsActive(defaults)
        menu.addAction(UIAlertAction(
            title: locationActive ? "Остановить гео-эксперимент №128" : "Гео-эксперимент №128: до отключения",
            style: locationActive ? .destructive : .default
        ) { _ in
            let now = Date().timeIntervalSince1970
            defaults.set(locationActive ? 0.0 : -1.0,
                         forKey: "GoldgramLocationLabUntilV1")
            if !locationActive {
                defaults.set(now, forKey: "GoldgramLocationLabStartedAtV1")
                defaults.set(now, forKey: "GoldgramLocationLabWindowEndV1")
                defaults.removeObject(forKey: "GoldgramLocationLabAttemptsV1")
                defaults.set(0, forKey: "GoldgramLocationLabTicksV1")
                defaults.set("starting", forKey: "GoldgramLocationLabStateV1")
            } else {
                defaults.set(now, forKey: "GoldgramLocationLabWindowEndV1")
            }
            NotificationCenter.default.post(
                name: Notification.Name("GoldgramLocationLabChanged"), object: nil)
            let message = locationActive
                ? "Сессия остановлена, SQLite не изменена."
                : "Включаются НАСТОЯЩИЕ обновления CoreLocation, но координаты НЕ записываются и НЕ отправляются в Telegram. iOS может запросить разрешение и покажет индикатор геолокации. В доступном фоновом времени до 3 проверенных обсуждений опрашиваются через MTProto. Возможен большой расход батареи. Режим остаётся включённым до ручного отключения в этом меню и возобновляется при запуске приложения. iOS может приостанавливать фоновую работу, поэтому непрерывное получение сообщений не гарантируется. Для теста включи слежение за нужным каналом."
            let alert = UIAlertController(title: "Гео-эксперимент №128",
                message: message, preferredStyle: .alert)
            alert.addAction(UIAlertAction(title: "Понятно", style: .default))
            self.present(alert, animated: true)
        })
        // #104: explicit monitoring preference, independent of the one-off test.
        // Channel folders include a verified broadcast source when available.
        if category == 2, let source = sources?.first(where: {
            ($0["peerKind"] as? NSNumber)?.int32Value == 3
        }) {
            menu.addAction(UIAlertAction(title: "Результат по комментариям", style: .default) { _ in
                goldgramResolveNativeMetadata(["action": "discussion_group", "accountId": NSNumber(value: account), "items": [source]]) { response in
                    let group = (response as NSDictionary)["peerId"] as? NSNumber
                    GoldgramArchiveReader.query(["mode": "discussion_score", "accountId": NSNumber(value: account),
                        "category": 2, "peerKind": 2, "peerId": group ?? NSNumber(value: 0),
                        "since": NSNumber(value: Int64((Date().timeIntervalSince1970 - 86400) * 1000))]) { result in
                        let message = result["status"] as? String == "ok"
                            ? "Сообщений с правкой: \(result["edited"] ?? 0). Оригинал сохранён до первой замеченной правки: \(result["before"] ?? 0)."
                            : "Нет данных по связанной группе."
                        let alert = UIAlertController(title: "Обсуждение · за 24 часа", message: message, preferredStyle: .alert)
                        alert.addAction(UIAlertAction(title: "Закрыть", style: .cancel))
                        self.present(alert, animated: true)
                    }
                }
            })
            menu.addAction(UIAlertAction(title: "Следить за комментариями канала", style: .default) { _ in
                self.updatePriorityDiscussion(source: source, enabled: true, account: account)
            })
            menu.addAction(UIAlertAction(title: "Отключить слежение за каналом", style: .default) { _ in
                self.updatePriorityDiscussion(source: source, enabled: false, account: account)
            })
        }
        menu.addAction(UIAlertAction(title: "Закрыть", style: .cancel))
        menu.popoverPresentationController?.barButtonItem = navigationItem.rightBarButtonItem
        present(menu, animated: true)
    }

    private func updatePriorityDiscussion(source: [String: Any], enabled: Bool, account: Int64) {
        guard boundAccount == account else { return }
        goldgramResolveNativeMetadata([
            "action": enabled ? "priority_discussion_add" : "priority_discussion_remove",
            "accountId": NSNumber(value: account), "items": [source]
        ]) { [weak self] response in
            guard let self else { return }
            let result = response as NSDictionary
            let status = result["status"] as? String ?? "unavailable"
            let count = (result["count"] as? NSNumber)?.intValue ?? 0
            let message: String
            switch status {
            case "enabled":
                message = "Связанная группа добавлена в приоритетные (\(count)/8). Приоритет действует, пока Swiftgram или доступное фоновое окно выполняют код. При полной приостановке iOS обновления не поступают."
            case "disabled":
                message = "Приоритетное наблюдение за этим каналом отключено. Обычная история Goldgram сохранена."
            case "limit_reached":
                message = "Достигнут предел 8 приоритетных обсуждений. Отключи другое в соответствующей папке."
            case "linked_group_unavailable":
                message = "Связанная группа не найдена в проверенных данных аккаунта. Открой комментарии под публикацией канала и повтори попытку."
            case "account_changed":
                message = "Telegram-аккаунт изменился. Открой архив заново."
            default:
                message = "Не удалось изменить наблюдение. Убедись, что сохранение оригиналов включено."
            }
            let alert = UIAlertController(title: enabled ? "Наблюдение за комментариями" : "Настройки наблюдения",
                                          message: message, preferredStyle: .alert)
            alert.addAction(UIAlertAction(title: "Понятно", style: .default))
            self.present(alert, animated: true)
        }
    }

    private func showCaptureDiagnosticReport(account: Int64, since: NSNumber?) {
        let defaults = UserDefaults.standard
        let geoStarted = defaults.double(forKey: "GoldgramLocationLabStartedAtV1")
        let geoRunning = Self.locationLabIsActive(defaults)
        // #137: while manually enabled the report window ends at the current
        // snapshot time, not at a made-up future deadline.
        let geoEnd = geoRunning ? Date().timeIntervalSince1970 :
            defaults.double(forKey: "GoldgramLocationLabWindowEndV1")
        let diagnosticSinceSeconds = (since?.doubleValue ?? 0.0) / 1000.0
        // A GEO OFF control test must not inherit a previous completed session.
        // A newly started diagnostic test may overlap an already-running GEO session.
        let geoInThisTest = geoStarted > 0 && geoEnd > geoStarted &&
            (geoStarted >= diagnosticSinceSeconds || (geoRunning && diagnosticSinceSeconds > 0))
        let geoQuerySince = max(geoStarted, diagnosticSinceSeconds)
        let traceRows: [GoldgramLocationLabReportRow] = {
            guard let data = defaults.data(forKey: "GoldgramLocationLabAttemptsV1"),
                  let rows = try? PropertyListDecoder().decode([GoldgramLocationLabReportRow].self, from: data) else { return [] }
            return Array(rows.suffix(12))
        }()
        let request: NSDictionary = [
            "accountId": NSNumber(value: account), "category": 3,
            "mode": "diagnostics", "since": since ?? NSNumber(value: 0),
            "geoSince": NSNumber(value: geoInThisTest ? Int64(geoQuerySince * 1000.0) : 0),
            "geoUntil": NSNumber(value: geoInThisTest ? Int64(geoEnd * 1000.0) : 0),
            "attemptTokens": traceRows.map { $0.token }
        ]
        GoldgramArchiveReader.query(request) { [weak self] answer in
            guard let self else { return }
            let status = answer["status"] as? String ?? "unavailable"
            let counts = UserDefaults.standard.dictionary(
                forKey: Self.diagnosticCountPrefix + String(account)) as? [String: Int] ?? [:]
            let stages: [(String, String)] = [
                ("serverEligible", "Новый оригинал из API"),
                ("writerAccepted", "Передан в SQLite writer"),
                ("postboxUnedited", "Postbox: без метки изменения"),
                ("postboxEdited", "Postbox: с меткой изменения"),
                ("postboxCaptureEnabled", "Postbox: захват включён"),
                ("sqliteLookupHit", "Оригинал найден через SQL bridge"),
                ("inlineKnown", "Inline: оригинал известен"),
                ("inlineUnknown", "Inline: оригинал неизвестен")
            ]
            var report = stages.map { "\($0.1): \(counts[$0.0] ?? 0)" }.joined(separator: "\n")
            if status == "ok" {
                report += "\n\nSQLite за период теста:"
                report += "\nСообщений: \(answer["observed"] ?? 0)"
                report += "\nС подтверждённым оригиналом: \(answer["known"] ?? 0)"
                report += "\nИзменённых без оригинала: \(answer["missingEdited"] ?? 0)"
                report += "\nВсего изменённых: \(answer["edited"] ?? 0)"
            } else {
                report += "\n\nSQLite: \(status)"
            }
            // #131: audit rows are created only on a first-baseline transition
            // and committed atomically with the existing SQLite original.
            func auditText(_ audit: [String: Any], heading: String) -> String {
                func count(_ field: String) -> Int64 {
                    return (audit[field] as? NSNumber)?.int64Value ?? 0
                }
                var lines = "\n\n\(heading)"
                lines += "\nПервичных оригиналов с SQLite COMMIT: \(count("committed"))"
                lines += "\nИсточник: сенсор \(count("sensor")), сворачивание \(count("minimized")), BGAppRefresh \(count("os")), обычные обновления \(count("live")), NotificationService \(count("notification"))"
                lines += "\nПо времени ПОСТУПЛЕНИЯ в очередь раньше редакции: \(count("beforeObservedEdit")) (старый критерий №131)"
                lines += "\nИз очереди вместе с/после редакции: \(count("afterOrWithEdit"))"
                lines += "\nПолучен вместе с edit-update (не заранее): \(count("withEdit"))"
                lines += "\nЭто местный порядок наблюдений, не доказательство времени первого изменения на сервере. Старые записи до #131 не переатрибутируются."
                return lines
            }
            if let audit = answer["evidence"] as? [String: Any] {
                report += auditText(audit, heading: "Доказательства записи оригиналов №131 (текущий тест):")
            } else {
                report += "\n\nАудит оригиналов №131 пока недоступен (не было инициализации новой служебной таблицы)."
            }
            // #133: current actual SQLite COMMIT window, not callback/queue.
            func statesText(_ value: [String: Any], title: String) -> String {
                func n(_ key: String) -> Int64 { (value[key] as? NSNumber)?.int64Value ?? 0 }
                var lines = "\n\n\(title)"
                lines += "\nФактических первичных COMMIT: \(n("total"))"
                lines += "\nКогда приложение в фоне: \(n("committedBg"))"
                lines += "\nКогда приложение на экране: \(n("committedFg"))"
                lines += "\nНеизвестное состояние: \(n("stateUnknown"))"
                lines += "\nПринято в фоне, COMMIT уже на экране: \(n("queuedBgCommittedFg"))"
                lines += "\nЭто состояние по локальному lifecycle в МОМЕНТ записи SQLite, а не доказательство непрерывной работы iOS."
                return lines
            }
            func editedText(_ value: [String: Any], title: String) -> String {
                func n(_ key: String) -> Int64 { (value[key] as? NSNumber)?.int64Value ?? 0 }
                var lines = "\n\n\(title)"
                lines += "\nРедакций (уникальных сообщений) за окно: \(n("edited"))"
                lines += "\nС оригиналом в SQLite сейчас: \(n("originalKnown"))"
                lines += "\nПервый COMMIT раньше ПЕРВОЙ зарегистрированной редакции: \(n("provenBefore"))"
                lines += "\nПервый COMMIT одновременно/после редакции: \(n("committedAfter"))"
                lines += "\nОригинал известен, но источник/COMMIT до №133 не установлен: \(n("unattributedKnown"))"
                lines += "\nРедакции без оригинала: \(n("missingOriginal"))"
                lines += "\nИз записанных заранее: в фоне \(n("beforeBg")), на экране \(n("beforeFg"))"
                lines += "\nИсточник заранее записанных: гео-сенсор \(n("fromGeoSensor")), сворачивание \(n("fromMinimized")), BGAppRefresh \(n("fromOS")), live \(n("fromLive")), история \(n("fromHistory")), прочие \(n("beforeOtherSource"))"
                lines += "\n№135: ПОЧЕМУ оригинала нет (локальная последовательность):"
                lines += "\nВпервые увидено около редакции (±2 сек): \(n("missingFirstSeenAtEdit"))"
                lines += "\nСообщение в SQLite было более чем за 2 сек до редакции, но оригинала нет: \(n("missingSeenEarlier"))"
                lines += "\nПервое наблюдение позже редакции более чем на 2 сек: \(n("missingSeenLater"))"
                lines += "\nЭто диагностические категории, НЕ доказательство восстановления или точного времени редактирования на сервере."
                lines += "\nРечь только о порядке наблюдений клиентом; серверное время редактирования может быть раньше."
                return lines
            }
            if let states = answer["commitStates"] as? [String: Any] {
                report += statesText(states, title: "Жизненный цикл SQLite COMMIT №133 (текущий тест):")
            }
            if let edits = answer["editedEvidence"] as? [String: Any] {
                report += editedText(edits, title: "Редакции + конкретные оригиналы №133 (текущий тест):")
            }
            // OS refresh evidence, never interpreted as proof of original delivery.
            let defaults = UserDefaults.standard
            func refreshDate(_ key: String) -> String {
                let timestamp = defaults.double(forKey: key)
                guard timestamp > 0 else { return "нет" }
                return self.dateFormatter.string(from: Date(timeIntervalSince1970: timestamp))
            }
            report += "\n\nФоновые проверки iOS:"
            report += "\nЗапрошено: \(refreshDate("GoldgramLastRefreshScheduledV1"))"
            report += "\nЗапущено системой: \(refreshDate("GoldgramLastRefreshStartedV1"))"
            report += "\nЗавершено: \(refreshDate("GoldgramLastRefreshFinishedV1"))"
            report += "\nПрервано: \(refreshDate("GoldgramLastRefreshExpiredV1"))"
            report += "\nЗапуск зависит от iOS, а завершение не гарантирует получение оригиналов."
            report += "\n\nГео-эксперимент №128 (координаты не записываются):"
            report += "\nСостояние: \(defaults.string(forKey: "GoldgramLocationLabStateV1") ?? "не запускался")"
            report += "\nСобытий CoreLocation: \(defaults.integer(forKey: "GoldgramLocationLabTicksV1"))"
            report += "\nПоследнее обновление: \(refreshDate("GoldgramLocationLabLastTickV1"))"
            report += "\nСобытие датчика не доказывает сохранение оригинала."
            if !geoInThisTest {
                report += "\nГео-сессия в этом диагностическом периоде НЕ запускалась. Старые события датчика выше — только история предыдущего эксперимента."
            } else {
                if geoRunning {
                    report += "\nГео-сессия этого теста: с \(self.dateFormatter.string(from: Date(timeIntervalSince1970: geoStarted))); включена до ручного отключения. Срез: \(self.dateFormatter.string(from: Date(timeIntervalSince1970: geoEnd)))"
                } else {
                    report += "\nГео-сессия этого теста: \(self.dateFormatter.string(from: Date(timeIntervalSince1970: geoStarted))) — \(self.dateFormatter.string(from: Date(timeIntervalSince1970: geoEnd)))"
                }
            }
            // #129: SQLite window counts reflect disk contents at report time,
            // not attribution to CoreLocation or the original capture timestamp.
            if let geoObserved = answer["geoObserved"] {
                report += "\n\nSQLite за окно гео-сессии №129:"
                report += "\nВпервые увиденных сообщений: \(geoObserved)"
                report += "\nС оригиналом в SQLite: \(answer["geoKnown"] ?? 0)"
                report += "\nИзменённых: \(answer["geoEdited"] ?? 0)"
                report += "\nИзменённых без оригинала: \(answer["geoMissingEdited"] ?? 0)"
                report += "\nЭто first_seen_at внутри окна, не доказательство получения из гео-пробуждения."
                if let geoAudit = answer["geoEvidence"] as? [String: Any] {
                    report += auditText(geoAudit, heading: "Аудит COMMIT за это гео-окно №131:")
                }
                if let states = answer["geoCommitStates"] as? [String: Any] {
                    report += statesText(states, title: "Фактические COMMIT в гео-окне №133:")
                }
                if let edits = answer["geoEditedEvidence"] as? [String: Any] {
                    report += editedText(edits, title: "Редакции и ранние оригиналы в гео-окне №133:")
                }
                if let buckets = answer["geoBuckets"] as? [[String: Any]] {
                    report += "\n\n№135: Фактические COMMIT по пятиминуткам гео-окна:"
                    if buckets.isEmpty { report += "\nНовых первичных COMMIT нет." }
                    for row in buckets {
                        func n(_ key: String) -> Int64 { (row[key] as? NSNumber)?.int64Value ?? 0 }
                        let fromMinute = n("slot") * 5
                        report += "\n\(fromMinute)–\(fromMinute + 5) мин: COMMIT \(n("total")), в фоне \(n("background")), источник geo sensor \(n("sensor")), сворачивание \(n("minimized")), live \(n("live"))"
                    }
                    report += "\nИсточник записи не доказывает, что CoreLocation вызвал поступление Telegram-сообщения. Времена относятся к SQLite COMMIT."
                }
            }
            if !traceRows.isEmpty {
                report += "\n\nОтдельный журнал фоновых попыток №129:"
                // No account/message IDs or raw tokens are displayed.
                let outcomes = (answer["attemptOutcomes"] as? [[String: Any]] ?? [])
                for (i, row) in traceRows.reversed().enumerated() {
                    report += "\n\n\(i + 1). \(self.dateFormatter.string(from: Date(timeIntervalSince1970: row.at))) · \(row.source) · \(row.appState)"
                    let reason = row.finalReason ?? (Date().timeIntervalSince1970 - row.at > 18.0
                        ? "нет завершения (вероятно отложено системой)" : "выполняется")
                    report += "\nРешение: \(row.decision); итог: \(reason); этап: \(row.stage)"
                    report += "\nАккаунт готов \(row.accountReady ? "да" : "нет"), целей на эту попытку \(row.targets) (№135: закреплённая + ротация ранее известных диалогов)"
                    report += "\nMTProto подписок/завершено \(row.rpcStarted)/\(row.rpcCompleted)"
                    report += "\nСервис принял \(row.rpcServiceAdded), ACK \(row.rpcAcknowledged) (не ответы API)"
                    report += "\nAPI difference/empty/tooLong/unavailable/error: \(row.apiDifference)/\(row.apiEmpty)/\(row.apiTooLong)/\(row.apiUnavailable)/\(row.apiErrors)"
                    report += "\nИз ответов API: новых \(row.newMessages), редакций \(row.edits)"
                    report += "\nВ очередь оригиналов из difference \(row.originalsQueued)"
                    report += "\nИстория: запущено \(row.historyStarted), ответов \(row.historyResponses), сообщений \(row.historyMessages), ошибок \(row.historyFailed), в очередь \(row.historyQueued)"
                    let editedFiltered = row.historySkippedEdited ?? 0
                    let emptyFiltered = row.historySkippedEmpty ?? 0
                    let peerFiltered = row.historyWrongPeer ?? 0
                    let unconverted = row.historyNotConverted ?? 0
                    let rejected = row.historyWriterRejected ?? 0
                    let knownSkipped = row.historySkippedKnown ?? 0
                    if row.historySkippedEdited != nil {
                        report += "\nФильтры API-снимка: уже изменённые \(editedFiltered), пустые \(emptyFiltered), чужие \(peerFiltered), не распознаны \(unconverted), writer отклонил \(rejected), уже в SQLite (без повторного writer) \(knownSkipped)"
                    }
                    if let flushed = row.writerFlushConfirmed {
                        report += "\n№136: очередь SQLite проверена при завершении: \(flushed ? "без зарегистрированных ошибок" : "не подтверждено"). Это НЕ гарантия отдельного COMMIT."
                    }
                    let accepted = row.historyQueued + row.originalsQueued
                    if let dbrow = outcomes.first(where: { ($0["token"] as? String) == row.token }) {
                        func n(_ key: String) -> Int64 { (dbrow[key] as? NSNumber)?.int64Value ?? 0 }
                        let processed = n("processed")
                        let failed = n("failed")
                        report += "\nSQLite для ЭТОЙ попытки №133: writer принял \(accepted), обработано \(processed), новых COMMIT \(n("newCommitted")), уже существовали \(n("alreadyKnown")), ошибок записи (best effort) \(failed), не подтверждено \(max(Int64(0), Int64(accepted) - processed - failed))"
                    } else if accepted > 0 {
                        report += "\nSQLite №133: \(accepted) принятых в очередь, подтверждений обработки пока нет (либо запись недоступна)."
                    }
                    if row.lateCallbacksIgnored > 0 {
                        report += "\nОтложенные callbacks вне окна 18с: \(row.lateCallbacksIgnored)"
                    }
                }
                report += "\nСчётчики очереди не доказывают сохранение оригиналов на диске."
            } else {
                report += "\n\nОтдельный журнал №129: событий пока нет."
            }
            // #115: examine a stuck foreground Updating BEFORE force-quitting.
            // These breadcrumbs contain no message texts, peer IDs or credentials.
            report += "\n\nСинхронизация №115/118:"
            report += "\nПоследний возврат: \(refreshDate("GoldgramForegroundLastActivatedV1"))"
            report += "\nПоследнее сворачивание: \(refreshDate("GoldgramForegroundLastDeactivatedV1"))"

            // #118: the UI sample is independent of transition events. A
            // timestamp reveals stale data instead of calling it "current".
            if let snapshotData = defaults.data(forKey: Self.foregroundUISamplePrefix + String(account)),
               let live = try? PropertyListDecoder().decode(GoldgramForegroundUISample.self, from: snapshotData) {
                let age = max(0, Int(Date().timeIntervalSince1970 - live.at))
                let freshness = age <= 25 ? "свежий" : "УСТАРЕЛ"
                report += "\n\nСрез UI №118: \(self.dateFormatter.string(from: Date(timeIntervalSince1970: live.at))), \(age) с назад (\(freshness))"
                report += "\nMTProto: \(live.rawNetwork), флаги \(live.mtprotoFlags)"
                report += "\nAccount: \(live.accountNetwork), менеджер \(live.stateManagerUpdating ? "1" : "0")"
                report += "\nВход заголовка: \(live.titleInputNetwork)"
                report += "\nЗаголовок: \(live.titleUpdating ? "Обновление" : "не Обновление"), активность \(live.titleActivity ? "1" : "0")"
                if live.rawNetwork == "online" && live.accountNetwork == "online" &&
                   !live.stateManagerUpdating && live.titleUpdating {
                    report += "\nПодтверждён разнобой: сеть и аккаунт online, заголовок всё ещё Updating."
                }
            } else {
                report += "\n\nСрез UI №118: нет. Оставь открытым список чатов на 10 секунд с включённой диагностикой."
            }
            let syncRows: [GoldgramForegroundSyncRow]
            if let data = defaults.data(forKey: Self.foregroundTracePrefix + String(account)),
               let decoded = try? PropertyListDecoder().decode([GoldgramForegroundSyncRow].self, from: data) {
                syncRows = decoded
            } else {
                syncRows = []
            }
            if syncRows.isEmpty {
                report += "\nПереходов пока нет. Запусти новый тест и сверни приложение."
            } else {
                let latest = syncRows.last(where: { $0.stage == "state" })
                if let latest, let raw = latest.rawNetwork {
                    let updating = latest.stateManagerUpdating ?? false
                    let flags = latest.mtprotoFlags ?? 0
                    let cause: String
                    if raw == "updating" {
                        if (flags & 4) != 0 && (flags & 8) != 0 {
                            cause = "MTProto: контекст + служебные задачи"
                        } else if (flags & 4) != 0 {
                            cause = "MTProto: обновление контекста"
                        } else if (flags & 8) != 0 {
                            cause = "MTProto: служебные задачи"
                        } else {
                            cause = "MTProto updating: флаги не подтверждены"
                        }
                    } else if raw == "online" && updating {
                        cause = "AccountStateManager.isUpdating"
                    } else {
                        cause = "нет подтверждённого зависшего Updating"
                    }
                    report += "\nПоследний зарегистрированный переход: сеть \(raw), менеджер \(updating ? "да" : "нет")"
                    report += "\nMTProto флаги: \(flags) (connected \((flags & 2) != 0 ? "да" : "нет"), context \((flags & 4) != 0 ? "да" : "нет"), service \((flags & 8) != 0 ? "да" : "нет"))"
                    report += "\nИсточник надписи: \(cause)"
                }
                report += "\nПоследние переходы (\(min(24, syncRows.count)) из \(syncRows.count)):"
                let labels: [String: String] = [
                    "pollDifference_begin": "getDifference: начало операции",
                    "getDifference_rpc_subscribed": "getDifference: RPC-подписка (не отправка)",
                    "getDifference_reply_difference": "getDifference: получен difference",
                    "getDifference_reply_slice": "getDifference: получен slice",
                    "getDifference_reply_empty": "getDifference: получен empty",
                    "getDifference_reply_too_long": "getDifference: получен tooLong",
                    "getState_fallback": "getState: запасной маршрут",
                    "pollDifference_reset_state": "getDifference: сброс состояния",
                    "pollDifference_replay_result": "getDifference: Postbox/replay обработан",
                    "state_manager_updating_on": "Менеджер: updating включён",
                    "state_manager_updating_off": "Менеджер: updating выключен"
                ]
                for row in syncRows.suffix(24) {
                    let when = self.dateFormatter.string(from: Date(timeIntervalSince1970: row.at))
                    if row.stage == "state" {
                        report += "\n\(when): MTProto \(row.rawNetwork ?? "?"), менеджер \((row.stateManagerUpdating ?? false) ? "1" : "0"), флаги \(row.mtprotoFlags ?? -1)"
                    } else {
                        let label = labels[row.stage] ?? (row.stage.hasPrefix("getDifference_error_code_")
                            ? "getDifference: ошибка RPC, код " + String(row.stage.dropFirst("getDifference_error_code_".count))
                            : row.stage)
                        report += "\n\(when): \(label)"
                    }
                }
            }
            report += "\nЕсли «Обновление» застряло, сохрани этот экран до перезапуска."

            let allSessions: [GoldgramBackgroundRunReport]
            if let data = UserDefaults.standard.data(forKey: "GoldgramBackgroundRefreshRunsV1"),
               let decoded = try? PropertyListDecoder().decode([GoldgramBackgroundRunReport].self, from: data) {
                allSessions = decoded
            } else {
                allSessions = []
            }
            let sessions = Array(allSessions.filter {
                $0.accountId == nil || $0.accountId == account
            }.suffix(4).reversed())
            if sessions.isEmpty {
                report += "\n\nЖурнал фоновых сеансов №108: пока пуст."
            } else {
                report += "\n\nЖурнал фоновых сеансов №108 (последние \(sessions.count)):"
                for (index, item) in sessions.enumerated() {
                    let reason: String
                    switch item.outcome {
                    case "running":
                        if Date().timeIntervalSince1970 - item.startedAt > 60.0 {
                            reason = "нет подтверждения завершения (устаревшая запись)"
                        } else {
                            reason = "выполняется / нет отметки завершения"
                        }
                    case "completion_unobserved": reason = "нет подтверждения завершения предыдущего запуска"
                    case "completed": reason = "завершён"
                    case "ios_expiration": reason = "остановлен iOS"
                    case "goldgram_deadline": reason = "лимит Goldgram 24 секунды"
                    case "no_targets": reason = "нет закреплённых обсуждений"
                    case "no_account": reason = "аккаунт не успел загрузиться"
                    case "capture_disabled": reason = "архив выключен"
                    case "already_running": reason = "другая проверка уже выполняется"
                    case "incomplete_requests": reason = "не все запросы завершены"
                    case "postbox_unreached": reason = "не дошли до списка обсуждений Postbox"
                    case "targets_unavailable": reason = "закрепления есть, но группы недоступны"
                    case "stale_reclaimed": reason = "зависшая попытка освобождена"
                    default: reason = item.outcome
                    }
                    report += "\n\n\(index + 1). \(self.dateFormatter.string(from: Date(timeIntervalSince1970: item.startedAt)))"
                    report += "\nИтог: \(reason)"
                    if let endedAt = item.endedAt {
                        let delay = max(0, endedAt - item.startedAt)
                        report += "\nЗавершение записано: +\(String(format: "%.1f", delay)) с календарного времени"
                        if delay > 24.0 { report += " (ПОСЛЕ 24с, не время работы iOS)" }
                    } else {
                        report += "\nФактическое окончание: не установлено"
                    }
                    if let reconciledAt = item.reconciledAt {
                        report += "\nСтарая запись отмечена при следующем запуске: \(self.dateFormatter.string(from: Date(timeIntervalSince1970: reconciledAt)))"
                    }
                    if let released = item.leaseReleasedAt {
                        report += "\nСетевое разрешение освобождено: +\(String(format: "%.1f", max(0, released - item.startedAt))) с (после фиксации состояния)"
                    }
                    if let ignored = item.lateEventsIgnored, ignored > 0 {
                        report += "\nПоздних событий отброшено №123: \(ignored) (за пределами 24с)"
                    }
                    let stageLabels: [String: String] = [
                        "task_invoked": "iOS вызвала обработчик",
                        "await_context": "ожидание контекста Telegram",
                        "context_ready": "контекст Telegram загружен",
                        "wakeup_lease_active": "менеджеру Telegram разрешена фоновая работа",
                        "await_account": "ожидание активного аккаунта",
                        "account_ready": "аккаунт определён",
                        "await_postbox": "ожидание доступа к Postbox",
                        "postbox_entered": "выполняется транзакция Postbox",
                        "postbox_checked": "настройки обсуждений прочитаны",
                        "capture_disabled": "захват сообщений выключен",
                        "telegram_requested": "запущена цепочка опроса (ещё не RPC)",
                        "inner_postbox_entered": "внутренняя транзакция Postbox началась",
                        "channel_state_ready": "состояние обсуждения получено",
                        "rpc_enqueued": "RPC передан сетевому сервису (отправка не подтверждена)",
                        "rpc_error": "RPC вернул ошибку",
                        "rpc_response": "получен типизированный RPC-ответ",
                        "resolve_forum_threads": "обработка веток обсуждений",
                        "resolve_poll_stories": "обработка связанных историй опроса",
                        "resolve_messages": "обработка связанных сообщений",
                        "resolve_stories": "обработка историй",
                        "resolve_peer_infos": "обработка данных участников",
                        "replay_started": "начата запись обновлений в Postbox",
                        "api_answered": "тип ответа Telegram классифицирован",
                        "replay_completed": "запись обновлений в Postbox завершена",
                        "no_account": "аккаунт не получен"
                    ]
                    report += "\nПоследний этап: \(stageLabels[item.phase ?? ""] ?? "нет данных №110")"
                    if let recorded = item.phaseAt {
                        report += " (\(self.dateFormatter.string(from: Date(timeIntervalSince1970: recorded))))"
                    }
                    if let configured = item.storedPinned {
                        report += "\nЗакреплений сохранено: \(configured)"
                        report += "\nНедоступные: канал \(item.rejectedPeer ?? 0), связь \(item.rejectedLink ?? 0), группа \(item.rejectedGroup ?? 0), доступ \(item.rejectedAccess ?? 0)"
                    } else {
                        report += "\nЗакрепления: не проверены (до Postbox не дошли)"
                    }
                    report += "\nВыбрано обсуждений: \(item.targets)"
                    report += "\nЦепочек опроса начато/завершено: \(item.requests)/\(item.completed)"
                    if item.leaseActivatedAt != nil || item.serviceMasterMode != nil {
                        let elapsed: (Double?) -> String = { time in
                            guard let time else { return "не достигнуто" }
                            let seconds = max(0, time - item.startedAt)
                            let value = String(format: "%.1f с", seconds)
                            return seconds > 24.0 ? value + " (ВНЕ окна 24с, ненадёжно)" : value
                        }
                        let postboxMaster = item.postboxMaster.map { $0 ? "да" : "нет" } ?? "нет данных"
                        let networkAllowed = item.networkAllowed.map { $0 ? "да" : "нет" } ?? "нет данных"
                        report += "\nШлюзы сети №114 (от запуска iOS):"
                        report += "\nLease менеджера: +\(elapsed(item.leaseActivatedAt))"
                        report += "\nРежим сервиса ДО освобождения: \(item.serviceMasterMode ?? "не получен"), впервые активен +\(elapsed(item.serviceMasterAt)), наблюдений \(item.serviceMasterTransitions ?? 0)"
                        report += "\nPostbox master: \(postboxMaster), впервые да +\(elapsed(item.postboxMasterAt)), наблюдений \(item.postboxMasterTransitions ?? 0)"
                        report += "\nСеть разрешена: \(networkAllowed), впервые да +\(elapsed(item.networkAllowedAt)), наблюдений \(item.networkAllowedTransitions ?? 0)"
                        report += "\nMTProto connecting впервые: +\(elapsed(item.firstConnectingAt))"
                        report += "\nRPC-подписка: +\(elapsed(item.rpcEnqueuedAt)), до лимита приложения ~\(item.rpcBudgetRemaining.map { String(format: "%.1f с", $0) } ?? "нет данных")"
                        if item.transportFlags != nil || item.rpcServiceAddedAt != nil {
                            report += "\nТранспорт №126: MTProto флаги \(item.transportFlags.map(String.init) ?? "нет данных")"
                            report += "\nMTProto Connected впервые: +\(elapsed(item.firstTransportConnectedAt))"
                            report += "\nЗапрос принят MTRequestMessageService: +\(elapsed(item.rpcServiceAddedAt)) (не подтверждение отправки)"
                            report += "\nMTProto ACK запроса: +\(elapsed(item.rpcAcknowledgedAt)) (не подтверждение ответа API)"
                            report += "\nУдаление запроса из сервиса: +\(elapsed(item.rpcServiceRemovedAt))"
                        }
                    }
                    if let status = item.networkStatus {
                        report += "\nMTProto: \(status), смен состояний \(item.networkTransitions ?? 0)"
                    }
                    if let firstOnlineAt = item.firstOnlineAt {
                        let seconds = max(0, firstOnlineAt - item.startedAt)
                        report += "\nПервый online: через \(Int(seconds)) с"
                        if seconds > 24.0 { report += " (ВНЕ окна 24с, ненадёжно)" }
                    }
                    if let attempts = item.rpcAttempts {
                        report += "\nRPC-подписок: \(attempts), ошибок \(item.rpcErrors ?? 0)"
                    }
                    if let rpcError = item.lastRpcError {
                        report += "\nПоследняя ошибка RPC: \(rpcError)"
                    }
                    if let responseAt = item.rpcResponseAt {
                        let seconds = max(0, responseAt - item.startedAt)
                        report += "\nПоследний ответ RPC: через \(Int(seconds)) с"
                        if seconds > 24.0 { report += " (ВНЕ окна 24с, ненадёжно)" }
                        report += ", final \(item.rpcFinal.map { $0 ? "да" : "нет" } ?? "неизвестно")"
                        if let pts = item.rpcPts { report += ", PTS \(pts)" }
                        if let timeout = item.rpcTimeout { report += ", timeout \(timeout) с" }
                    }
                    report += "\nОтветы API: обычных \(item.difference), пустых \(item.empty), слишком длинных \(item.tooLong), недоступных \(item.unavailable)"
                    report += "\nВ ответах API: новых \(item.returnedNew), редакций \(item.returnedEdits)"
                    if let total = item.tooLongSnapshotMessages {
                        let withEdit = item.tooLongWithEditMarker ?? 0
                        let withoutEdit = item.tooLongWithoutEditMarker ?? 0
                        report += "\nСнимок tooLong №120: сообщений \(total), с меткой редакции \(withEdit), без метки \(withoutEdit), прочих/нераспознанных \(max(0, total - withEdit - withoutEdit))"
                        report += "\nИз снимка в очередь оригиналов: \(item.tooLongOriginalsQueued ?? 0)"
                        report += "\nБез метки редакции ≠ доказательство прежней истории; уже изменённые снимки не считаем оригиналами."
                    }
                    if let started = item.labHistoryStarted {
                        report += "\nFull Capture Lab №127: запросов свежей истории \(started), завершено \(item.labHistoryCompleted ?? 0)"
                        report += "\nЗавершение снимка не доказывает, что оригинал записан на диск."
                    }
                    report += "\nОригиналов поставлено в очередь SQLite: \(item.originalsQueued)"
                }
            }
            report += "\nЭто счётчики запросов и очереди, не подтверждение сохранения оригиналов на диск."

            report += "\n\nСчётчики относятся только к выбранному аккаунту. Повторная доставка может увеличить значения."
            let alert = UIAlertController(title: "Результат диагностического теста",
                                          message: report, preferredStyle: .alert)
            alert.addAction(UIAlertAction(title: "Закрыть", style: .default))
            self.present(alert, animated: true)
        }
    }


    // Goldgram Bridge Live: explicit pairing; the existing archive SQLite is
    // still the sole receiver. All credentials are kept by GoldgramLiveBridge
    // in Keychain and never included in screenshots/log messages.
    @objc private func showLiveMenu() {
        guard let account = GoldgramArchiveReader.activeAccountId()?.int64Value,
              account > 0 else {
            showPhone8ImportResult("Для Live сначала выберите Telegram-аккаунт.")
            return
        }
        let bridge = GoldgramLiveBridge.shared
        let enabled = bridge.isEnabled(account: account)
        let automatic = bridge.automaticRoutingEnabled(account: account)
        let report = "Состояние: \(enabled ? "включено" : "выключено")\n" +
            "Маршрут: \(bridge.currentRouteDescription(account: account))\n" +
            "\(bridge.statusForAccount(account))\n\n" +
            "Live работает по HTTPS через локальную сеть или личный VPS. " +
            "Пока Swiftgram активен, проверки выполняются примерно раз в 12 секунд. " +
            "При приостановке iOS события накапливаются на iPhone 8."
        let alert = UIAlertController(title: "Goldgram Bridge Live",
                                      message: report, preferredStyle: .actionSheet)
        alert.addAction(UIAlertAction(title: "Подключить iPhone 8", style: .default) { [weak self] _ in
            self?.showLivePairing(account: account)
        })
        alert.addAction(UIAlertAction(title: "Настроить адреса и порты", style: .default) { [weak self] _ in
            self?.showLiveRoutes(account: account)
        })
        if enabled {
            alert.addAction(UIAlertAction(title: "Выбрать маршрут вручную", style: .default) { [weak self] _ in
                self?.showLiveManualRoute(account: account)
            })
            alert.addAction(UIAlertAction(
                title: automatic ? "Отключить авто-маршрут" : "Включить авто-маршрут",
                style: .default) { [weak self] _ in
                let ok = bridge.setAutomaticRouting(account: account, enabled: !automatic)
                self?.showPhone8ImportResult(ok
                    ? (!automatic
                        ? "Автомаршрут включён: LAN → основной → дополнительный → резервный сервер. TLS PIN, токен и курсоры общие."
                        : "Автомаршрут выключен; используется адрес, сохранённый вручную.")
                    : "Не удалось изменить маршрут; проверь настройки Live.")
            })
            alert.addAction(UIAlertAction(title: "Диагностика Live", style: .default) { [weak self] _ in
                self?.showPhone8ImportResult(bridge.healthReport(account: account))
            })
            alert.addAction(UIAlertAction(title: "Синхронизировать сейчас", style: .default) { _ in
                bridge.pollNow()
            })
            alert.addAction(UIAlertAction(title: "Отключить Live", style: .destructive) { _ in
                bridge.disable(account: account)
            })
        }
        alert.addAction(UIAlertAction(title: "Отмена", style: .cancel))
        if let pop = alert.popoverPresentationController {
            pop.sourceView = view
            pop.sourceRect = CGRect(x: view.bounds.midX, y: 32, width: 1, height: 1)
        }
        present(alert, animated: true)
    }

    private func showLiveRoutes(account: Int64) {
        let bridge = GoldgramLiveBridge.shared
        let routes = bridge.routeSettings(account: account)
        let alert = UIAlertController(title: "Goldgram · адреса маршрутов",
            message: "Поля сверху вниз:\n1. LAN\n2. Основной F3 Cloud\n3. Дополнительный F3 Cloud\n4. Резервный RUVDS\n\nФормат IP:порт. Поля 1–2 обязательны; 3–4 можно очистить для отключения. Только свои доверенные ретрансляторы. Если выбранный вручную адрес удалён или изменён, выбирается LAN. PIN и секрет не меняются.",
            preferredStyle: .alert)
        for index in 0..<4 {
            alert.addTextField { field in
                field.placeholder = GoldgramLiveRoutePolicy.labels[index]
                field.accessibilityLabel = GoldgramLiveRoutePolicy.labels[index]
                field.clearButtonMode = .whileEditing
                field.text = routes[index]
                field.keyboardType = .numbersAndPunctuation
                field.autocorrectionType = .no
            }
        }
        alert.addAction(UIAlertAction(title: "Отмена", style: .cancel))
        alert.addAction(UIAlertAction(title: "Подтвердить адреса", style: .default) { [weak self, weak alert] _ in
            let inputs = alert?.textFields?.map { $0.text ?? "" } ?? []
            let ok = bridge.saveRoutes(account: account, inputs: inputs)
            self?.showPhone8ImportResult(ok
                ? "Маршруты сохранены. Для проверки выберите нужный маршрут вручную; секрет, PIN и архив не изменены."
                : "Проверь IPv4, порты 1–65535, обязательные поля и отсутствие дубликатов.")
        })
        present(alert, animated: true)
    }

    private func showLiveManualRoute(account: Int64) {
        let bridge = GoldgramLiveBridge.shared
        let alert = UIAlertController(title: "Ручной маршрут",
            message: "Автомаршрут будет выключен. Другие серверы не используются при сбое.",
            preferredStyle: .alert)
        for (index, host) in bridge.routeSettings(account: account).enumerated() where !host.isEmpty {
            alert.addAction(UIAlertAction(title: "\(GoldgramLiveRoutePolicy.labels[index]) · \(host)", style: .default) { [weak self] _ in
                let ok = bridge.selectManualRoute(account: account, host: host)
                self?.showPhone8ImportResult(ok ? "Ручной маршрут: \(host). Проверь статус Live и тестовую доставку." : "Не удалось выбрать маршрут.")
            })
        }
        alert.addAction(UIAlertAction(title: "Отмена", style: .cancel))
        present(alert, animated: true)
    }

    private func showLivePairing(account: Int64) {
        let bridge = GoldgramLiveBridge.shared
        let alert = UIAlertController(
            title: "iPhone 8 · защищённое подключение",
            message: "Введи один из подтверждённых адресов в формате IP:порт, SHA-256 сертификата и секрет. Адреса редактируются отдельно в меню Live. При смене адреса существующий секрет можно не вводить.",
            preferredStyle: .alert)
        alert.addTextField { field in
            field.placeholder = "IP:порт"
            field.text = bridge.configuredHost(account: account)
            field.keyboardType = .numbersAndPunctuation
            field.autocorrectionType = .no
        }
        alert.addTextField { field in
            field.placeholder = "SHA256 сертификата — 64 символа"
            field.text = bridge.configuredPin(account: account)
            field.autocorrectionType = .no
            field.autocapitalizationType = .none
        }
        alert.addTextField { field in
            field.placeholder = "Секрет (пусто — сохранить прежний)"
            field.isSecureTextEntry = true
            field.autocorrectionType = .no
            field.autocapitalizationType = .none
        }
        alert.addAction(UIAlertAction(title: "Отмена", style: .cancel))
        alert.addAction(UIAlertAction(title: "Включить Live", style: .default) { [weak self] _ in
            let inputs = alert.textFields ?? []
            guard inputs.count == 3,
                  bridge.configure(account: account,
                                   host: inputs[0].text ?? "",
                                   pin: inputs[1].text ?? "",
                                   token: inputs[2].text ?? "") else {
                self?.showPhone8ImportResult(
                    "Не удалось включить Live. Проверь IP, отпечаток сертификата и секрет подключения.")
                return
            }
            self?.showPhone8ImportResult(
                "Goldgram Bridge Live включён.\n\n" +
                "После подключения события будут импортироваться примерно каждые 12 секунд, " +
                "пока Swiftgram работает. Статус — в меню Live.")
        })
        present(alert, animated: true)
    }

    // #185: one-time, opt-in proof of import. A later transport can reuse the
    // account-checked SQLite importer without changing these archives.
    @objc private func importPhone8File() {
        guard GoldgramArchiveReader.activeAccountId()?.int64Value != nil else {
            showPhone8ImportResult("Сначала откройте архив нужного Telegram-аккаунта.")
            return
        }
        let picker = UIDocumentPickerViewController(forOpeningContentTypes: [.json], asCopy: true)
        picker.delegate = self
        picker.allowsMultipleSelection = false
        present(picker, animated: true)
    }

    public func documentPicker(_ controller: UIDocumentPickerViewController,
                               didPickDocumentsAt urls: [URL]) {
        guard let account = GoldgramArchiveReader.activeAccountId()?.int64Value,
              let url = urls.first else {
            showPhone8ImportResult("Аккаунт не выбран или файл не получен.")
            return
        }
        let accessed = url.startAccessingSecurityScopedResource()
        defer { if accessed { url.stopAccessingSecurityScopedResource() } }
        guard let attributes = try? FileManager.default.attributesOfItem(atPath: url.path),
              let size = attributes[.size] as? NSNumber, size.intValue <= 1_000_000,
              let data = try? Data(contentsOf: url), data.count <= 1_000_000 else {
            showPhone8ImportResult("Нужен тестовый JSON размером не более 1 МБ.")
            return
        }
        GoldgramHistoryStore.importPhone8Bundle(data, accountId: account) { [weak self] result in
            guard let self else { return }
            let message: String
            if result["wrongAccount"] != nil {
                message = "Отказ: Telegram-аккаунты iPhone 8 и Swiftgram не совпадают."
            } else if result["disabled"] != nil {
                message = "Архив выключен или активный Telegram-аккаунт изменился."
            } else if result["error"] != nil || result["invalid"] == 1 && result.count == 1 {
                message = "Не удалось импортировать пакет. Существующая история не изменена."
            } else {
                let imported = result["imported"] ?? 0
                let edits = result["edits"] ?? 0
                let deletes = result["deletions"] ?? 0
                let pending = result["pending"] ?? 0
                let dup = result["duplicates"] ?? 0
                let unclassified = result["unknownChannels"] ?? 0
                let conflicts = result["conflicts"] ?? 0
                let invalid = result["invalid"] ?? 0
                message = "Подтверждено оригиналов: \(imported)\n" +
                    "Новых записей редакций: \(edits)\n" +
                    "Событий удаления: \(deletes)\n" +
                    "Спорных записей на проверку: \(pending)\n" +
                    "Повторов: \(dup)\n" +
                    "Неопределённых каналов: \(unclassified)\n" +
                    "Конфликтов: \(conflicts)\n" +
                    "Отклонённых строк: \(invalid)\n\n" +
                    "Существующие оригиналы и история не перезаписывались."
                if GoldgramArchiveReader.activeAccountId()?.int64Value == account {
                    self.load(reset: true)
                }
            }
            self.showPhone8ImportResult(message)
        }
    }

    private func showPhone8ImportResult(_ message: String) {
        let alert = UIAlertController(title: "Goldgram Bridge · iPhone 8",
                                      message: message, preferredStyle: .alert)
        alert.addAction(UIAlertAction(title: "Закрыть", style: .default))
        present(alert, animated: true)
    }


    // #254: separate search view reuses archive cells, metadata and exact jump.
    @objc private func openArchiveSearch() {
        presentArchiveSearch(author: nil)
    }

    private func presentArchiveSearch(author: (kind: Int32, id: Int64, name: String)?) {
        guard let active = GoldgramArchiveReader.activeAccountId()?.int64Value,
              active == boundAccount else { return }
        let child = GoldgramArchiveScreen(category: category, sources: sources,
                                          displayName: displayName, isLocalSearch: true)
        child.boundAccount = active
        child.archiveSearchAuthor = author
        child.archiveSearchSubmitted = author != nil
        self.preserveListOnNextAppearance = true
        navigationController?.pushViewController(child, animated: true)
    }

    private func setupArchiveSearch() {
        title = "Поиск в архиве"
        archiveSearchBar.placeholder = "Текст оригинала или редакции"
        archiveSearchBar.delegate = self
        archiveSearchBar.autocorrectionType = .no
        archiveSearchBar.returnKeyType = .search
        archiveSearchType.selectedSegmentIndex = category == 3 ? 2 : category == 4 ? 1 : 0
        archiveSearchPeriod.selectedSegmentIndex = 0
        archiveSearchScope.selectedSegmentIndex = sources == nil ? 1 : 0
        let button = UIButton(type: .system)
        button.setTitle("Найти", for: .normal)
        button.addTarget(self, action: #selector(submitArchiveSearch), for: .touchUpInside)
        archiveAuthorButton.addTarget(self, action: #selector(clearArchiveAuthor), for: .touchUpInside)
        updateArchiveAuthorButton()
        let caption = UILabel()
        caption.text = "Период — по последнему событию в архиве. Поиск только по сохранённым записям."
        caption.font = .preferredFont(forTextStyle: .footnote)
        caption.textColor = .secondaryLabel
        caption.numberOfLines = 0
        let controls = UIStackView()
        controls.axis = .vertical
        controls.spacing = 7
        controls.translatesAutoresizingMaskIntoConstraints = false
        controls.addArrangedSubview(archiveSearchBar)
        if sources != nil { controls.addArrangedSubview(archiveSearchScope) }
        controls.addArrangedSubview(archiveSearchType)
        controls.addArrangedSubview(archiveSearchPeriod)
        controls.addArrangedSubview(archiveAuthorButton)
        controls.addArrangedSubview(button)
        controls.addArrangedSubview(caption)
        archiveSearchBar.heightAnchor.constraint(equalToConstant: 50).isActive = true
        for control in [archiveSearchType, archiveSearchPeriod, archiveSearchScope] {
            if control.superview != nil { control.heightAnchor.constraint(equalToConstant: 32).isActive = true }
            control.addTarget(self, action: #selector(archiveSearchFilterChanged), for: .valueChanged)
        }
        button.heightAnchor.constraint(greaterThanOrEqualToConstant: 44).isActive = true
        archiveAuthorButton.heightAnchor.constraint(greaterThanOrEqualToConstant: 35).isActive = true
        let header = UIView(frame: CGRect(x: 0, y: 0, width: tableView.bounds.width,
                                          height: sources == nil ? 275 : 315))
        header.autoresizingMask = [.flexibleWidth]
        header.addSubview(controls)
        NSLayoutConstraint.activate([
            controls.leadingAnchor.constraint(equalTo: header.leadingAnchor, constant: 16),
            controls.trailingAnchor.constraint(equalTo: header.trailingAnchor, constant: -16),
            controls.topAnchor.constraint(equalTo: header.topAnchor, constant: 8),
            controls.bottomAnchor.constraint(equalTo: header.bottomAnchor, constant: -8)
        ])
        tableView.tableHeaderView = header
        tableView.rowHeight = UITableView.automaticDimension
        tableView.estimatedRowHeight = 110
        status = "Введите текст или выберите фильтры и нажмите «Найти»"
        let refresh = UIBarButtonItem(image: UIImage(systemName: "arrow.clockwise"),
                                      style: .plain, target: self, action: #selector(submitArchiveSearch))
        refresh.accessibilityLabel = "Повторить поиск"
        navigationItem.rightBarButtonItem = refresh
    }

    private func updateArchiveAuthorButton() {
        archiveAuthorButton.setTitle(archiveSearchAuthor.map { "Автор: \($0.name) · сбросить" }
            ?? "Все авторы · выбрать из результата долгим нажатием", for: .normal)
        archiveAuthorButton.isEnabled = archiveSearchAuthor != nil
        archiveAuthorButton.titleLabel?.font = .preferredFont(forTextStyle: .footnote)
        archiveAuthorButton.titleLabel?.lineBreakMode = .byTruncatingTail
    }

    @objc private func clearArchiveAuthor() {
        archiveSearchAuthor = nil
        updateArchiveAuthorButton()
        submitArchiveSearch()
    }

    @objc private func archiveSearchFilterChanged() {
        if archiveSearchSubmitted { submitArchiveSearch() }
    }

    public func searchBarSearchButtonClicked(_ searchBar: UISearchBar) {
        submitArchiveSearch()
    }

    public func searchBar(_ searchBar: UISearchBar, textDidChange searchText: String) {
        guard isLocalSearch, archiveSearchSubmitted else { return }
        generation += 1
        inFlight = false
        archiveSearchSubmitted = false
        items = []; displayItems = []; hasMore = false
        status = "Нажмите «Найти»"
        tableView.reloadData()
    }

    @objc private func submitArchiveSearch() {
        guard isLocalSearch else { return }
        archiveSearchBar.resignFirstResponder()
        archiveSearchNeedle = (archiveSearchBar.text ?? "").trimmingCharacters(in: .whitespacesAndNewlines)
        guard archiveSearchNeedle.count <= 200 else {
            generation += 1
            inFlight = false
            archiveSearchSubmitted = false
            items = []; displayItems = []; hasMore = false
            status = "Введите не более 200 символов"
            tableView.reloadData(); return
        }
        let now = Date()
        let start: Date?
        switch archiveSearchPeriod.selectedSegmentIndex {
        case 1: start = Calendar.current.startOfDay(for: now)
        case 2: start = Calendar.current.date(byAdding: .day, value: -7, to: now)
        case 3: start = Calendar.current.date(byAdding: .day, value: -30, to: now)
        default: start = nil
        }
        archiveSearchSince = start.map { Int64($0.timeIntervalSince1970 * 1000) } ?? 0
        archiveSearchSubmitted = true
        loadArchiveSearch(reset: true)
    }

    private func loadArchiveSearch(reset: Bool) {
        guard archiveSearchSubmitted else { return }
        if reset {
            generation += 1
            inFlight = false
            items = []; displayItems = []; hasMore = false
            archiveSearchOffset = 0
            status = "Поиск…"
            tableView.reloadData()
        }
        guard !inFlight else { return }
        guard let active = GoldgramArchiveReader.activeAccountId()?.int64Value, active > 0,
              boundAccount == nil || boundAccount == active else {
            items = []; displayItems = []; hasMore = false
            status = "Аккаунт изменён — откройте архив заново"
            tableView.reloadData(); return
        }
        boundAccount = active
        let offset = archiveSearchOffset
        guard offset <= 5000 else { hasMore = false; tableView.reloadData(); return }
        inFlight = true
        let callGeneration = generation
        let scope = archiveSearchScope.selectedSegmentIndex == 0 ? sources : nil
        GoldgramArchiveReader.searchLocal(accountId: active, needle: archiveSearchNeedle,
            sources: scope, event: archiveSearchType.selectedSegmentIndex, since: archiveSearchSince,
            authorKind: archiveSearchAuthor?.kind, authorId: archiveSearchAuthor?.id, offset: offset) { [weak self] answer in
            guard let self, self.generation == callGeneration else { return }
            self.inFlight = false
            guard GoldgramArchiveReader.activeAccountId()?.int64Value == active else {
                self.items = []; self.displayItems = []; self.hasMore = false
                self.status = "Аккаунт изменён — откройте архив заново"
                self.tableView.reloadData(); return
            }
            guard answer["status"] as? String == "ok" else {
                let anchor = self.captureViewport()
                self.status = answer["status"] as? String == "no_archive"
                    ? "Локальный архив ещё не создан" : "Не удалось выполнить поиск"
                self.hasMore = false
                self.reloadKeepingViewport(anchor); return
            }
            let page = answer["items"] as? [[String: Any]] ?? []
            self.archiveSearchOffset += page.count
            var keys = Set(self.items.map { Self.key($0) })
            let uniquePage = page.filter { keys.insert(Self.key($0)).inserted }
            let anchor = reset ? nil : self.captureViewport()
            let displayOffset = self.items.count
            self.items.append(contentsOf: uniquePage)
            self.displayItems = self.items
            self.hasMore = (answer["hasMore"] as? Bool ?? false) && self.archiveSearchOffset <= 5000
            self.status = "Совпадений нет"
            self.reloadKeepingViewport(anchor)
            self.decorate(uniquePage, accountId: active) { [weak self] enriched in
                guard let self, self.generation == callGeneration,
                      GoldgramArchiveReader.activeAccountId()?.int64Value == active else { return }
                let anchor = self.captureViewport()
                for (index, row) in enriched.enumerated() {
                    let slot = displayOffset + index
                    guard self.items.indices.contains(slot),
                          Self.key(self.items[slot]) == Self.key(row) else { continue }
                    self.items[slot] = row
                }
                self.displayItems = self.items
                self.reloadKeepingViewport(anchor)
            }
        }
    }

    private func archiveAuthor(_ entry: [String: Any]) -> (kind: Int32, id: Int64, name: String)? {
        guard let kind = (entry["senderKind"] as? NSNumber)?.int32Value, (0...3).contains(kind),
              let id = (entry["senderId"] as? NSNumber)?.int64Value, id > 0 else { return nil }
        return (kind, id, entry["senderName"] as? String ?? "Автор #\(id)")
    }

    private func filterArchiveAuthor(_ author: (kind: Int32, id: Int64, name: String)) {
        guard GoldgramArchiveReader.activeAccountId()?.int64Value == boundAccount else { return }
        if !isLocalSearch { presentArchiveSearch(author: author); return }
        archiveSearchAuthor = author
        updateArchiveAuthorButton()
        submitArchiveSearch()
    }

    public override func viewDidLoad() {
        super.viewDidLoad()
        NotificationCenter.default.addObserver(
            self, selector: #selector(didCommitLiveArchiveChange(_:)),
            name: Notification.Name("GoldgramArchiveChanged"), object: nil)
        if isLocalSearch { setupArchiveSearch(); archiveAppearance.applyTable(self); return }
        // #244: keep immediate refresh visible; move ALL former top-bar tools
        // into a single menu without changing their existing handlers.
        let refreshButton = UIBarButtonItem(image: UIImage(systemName: "arrow.clockwise"),
                                            style: .plain, target: self,
                                            action: #selector(refreshArchiveManually))
        refreshButton.accessibilityLabel = "Обновить архив"
        let toolsButton = UIBarButtonItem(image: UIImage(systemName: "ellipsis.circle"),
                                          style: .plain, target: self,
                                          action: #selector(showArchiveTools))
        toolsButton.accessibilityLabel = "Инструменты Goldgram"
        let searchButton = UIBarButtonItem(image: UIImage(systemName: "magnifyingglass"),
                                            style: .plain, target: self, action: #selector(openArchiveSearch))
        searchButton.accessibilityLabel = "Поиск по локальному архиву"
        navigationItem.rightBarButtonItems = [toolsButton, searchButton, refreshButton]
        title = displayName ?? (category == 4 ? "Изменённые сообщения" :
             category == 0 ? "Личные сообщения" :
             category == 1 ? "Группы и чаты" : category == 3 ? "Удалённые сообщения" : "Каналы")
        if category == 2 && sources != nil {
            let header = UIView(frame: CGRect(x: 0, y: 0, width: 320, height: 62))
            let filter = UISegmentedControl(items: ["Все", "Публикации", "Комментарии"])
            filter.selectedSegmentIndex = 0
            filter.translatesAutoresizingMaskIntoConstraints = false
            filter.addTarget(self, action: #selector(didChangeChannelFilter(_:)),
                             for: .valueChanged)
            header.addSubview(filter)
            NSLayoutConstraint.activate([
                filter.leadingAnchor.constraint(equalTo: header.leadingAnchor, constant: 16),
                filter.trailingAnchor.constraint(equalTo: header.trailingAnchor, constant: -16),
                filter.topAnchor.constraint(equalTo: header.topAnchor, constant: 10),
                filter.heightAnchor.constraint(equalToConstant: 36)
            ])
            tableView.tableHeaderView = header
        }
        tableView.rowHeight = UITableView.automaticDimension
        tableView.estimatedRowHeight = 110
        archiveAppearance.applyTable(self)
    }

    @objc private func refreshArchiveManually() {
        // Manual refresh intentionally returns to the newest page.
        tableView.setContentOffset(CGPoint(x: tableView.contentOffset.x, y: -tableView.adjustedContentInset.top), animated: false)
        load(reset: true)
    }

    @objc private func showArchiveTools() {
        let sheet = UIAlertController(title: "Инструменты Goldgram",
                                      message: nil, preferredStyle: .actionSheet)
        sheet.addAction(UIAlertAction(title: "Goldgram Live",
                                      style: .default) { [weak self] _ in
            self?.showLiveMenu()
        })
        sheet.addAction(UIAlertAction(title: "Импорт с iPhone 8",
                                      style: .default) { [weak self] _ in
            self?.importPhone8File()
        })
        sheet.addAction(UIAlertAction(title: "Тест и диагностика",
                                      style: .default) { [weak self] _ in
            self?.captureDiagnosticMenu()
        })
        sheet.addAction(UIAlertAction(title: "Выгрузки",
                                      style: .default) { [weak self] _ in
            self?.showProcessDiagnostics()
        })
        sheet.addAction(UIAlertAction(title: "Отмена", style: .cancel))
        if let popover = sheet.popoverPresentationController {
            popover.barButtonItem = navigationItem.rightBarButtonItems?.first
        }
        present(sheet, animated: true)
    }

    public override func viewDidLayoutSubviews() {
        super.viewDidLayoutSubviews()
        guard isLocalSearch, let header = tableView.tableHeaderView else { return }
        let width = tableView.bounds.width
        guard width > 0 else { return }
        let size = header.systemLayoutSizeFitting(
            CGSize(width: width, height: UIView.layoutFittingCompressedSize.height),
            withHorizontalFittingPriority: .required, verticalFittingPriority: .fittingSizeLevel)
        if size.height > 0 && (abs(header.frame.height - size.height) > 1 ||
                               abs(header.frame.width - width) > 1) {
            header.frame = CGRect(x: 0, y: 0, width: width, height: ceil(size.height))
            tableView.tableHeaderView = header
        }
    }

    public override func viewWillAppear(_ animated: Bool) {
        super.viewWillAppear(animated)
        if isLocalSearch {
            if let boundAccount, GoldgramArchiveReader.activeAccountId()?.int64Value != boundAccount {
                generation += 1
                inFlight = false
                archiveSearchSubmitted = false
                items = []; displayItems = []; hasMore = false
                status = "Аккаунт изменён — откройте архив заново"
                tableView.reloadData()
            } else if archiveSearchSubmitted && items.isEmpty && !inFlight {
                loadArchiveSearch(reset: true)
            }
            preserveListOnNextAppearance = false
            return
        }
        // On an already-running Live session, merely starting the timer can
        // leave us waiting for its next 12-second tick. Poll immediately.
        GoldgramLiveBridge.shared.pollNow()
        if let account = GoldgramArchiveReader.activeAccountId()?.int64Value {
            GoldgramArchiveReader.runJournalAutoclearIfDue(
                forAccount: NSNumber(value: account))
            restoreFolderSnapshot(account: account)
        }
        if self.preserveListOnNextAppearance,
           GoldgramArchiveReader.activeAccountId()?.int64Value == self.boundAccount {
            self.preserveListOnNextAppearance = false
            return
        }
        self.preserveListOnNextAppearance = false
        load(reset: true)
    }

    // Only refresh the visible archive of the account whose SQLite COMMIT
    // succeeded. Rapid catch-up batches are debounced so the list isn't
    // repeatedly redrawn while the backlog is still being imported.
    @objc private func didCommitLiveArchiveChange(_ note: Notification) {
        // Historical Postbox-only sweeps do not change archive rows.
        if note.userInfo?["inlineOnly"] as? Bool == true { return }
        if note.userInfo?["journalPurge"] as? Bool == true {
            Self.fastFolderCache.removeAllObjects()
        }
        guard let account = (note.object as? NSNumber)?.int64Value,
              account == boundAccount,
              GoldgramArchiveReader.activeAccountId()?.int64Value == account,
              isViewLoaded else { return }
        if isLocalSearch {
            if note.userInfo?["journalPurge"] as? Bool == true {
                generation += 1
                inFlight = false
                archiveSearchSubmitted = false
                items = []; displayItems = []; hasMore = false
                status = "Архив очищен — повторите поиск"
                tableView.reloadData()
            }
            return
        }
        // Purge is not ordinary Live growth: invalidate displayed rows and
        // outstanding callbacks even while paged/hidden.
        if note.userInfo?["journalPurge"] as? Bool == true {
            liveRefreshWork?.cancel(); liveRefreshWork = nil
            generation += 1
            inFlight = false
            items = []; displayItems = []; hasMore = false
            hasLoadedAdditionalPage = false
            preserveListOnNextAppearance = false
            status = "Загрузка истории…"
            setPendingLiveRefresh(false)
            tableView.reloadData()
            if view.window != nil { load(reset: true) }
            return
        }
        guard view.window != nil else { return }
        guard canAutoRefreshArchive else { setPendingLiveRefresh(true); return }
        // #235: throttle, not a trailing debounce. Continuous packets must
        // not postpone the FIRST visible update until the backlog is empty.
        if liveRefreshWork != nil { return }
        scheduleLiveRefresh(account: account)
    }

    private func scheduleLiveRefresh(account: Int64) {
        let work = DispatchWorkItem { [weak self] in
            guard let self else { return }
            self.liveRefreshWork = nil
            guard self.isViewLoaded, self.view.window != nil,
                  self.boundAccount == account,
                  GoldgramArchiveReader.activeAccountId()?.int64Value == account else { return }
            guard self.canAutoRefreshArchive else { self.setPendingLiveRefresh(true); return }
            if self.inFlight {
                self.scheduleLiveRefresh(account: account)
                return
            }
            self.load(reset: true, live: true)
        }
        liveRefreshWork = work
        DispatchQueue.main.asyncAfter(deadline: .now() + .milliseconds(350), execute: work)
    }

    private static func key(_ row: [String: Any]) -> String {
        let kind = (row["peerKind"] as? NSNumber)?.int32Value ?? -1
        let peer = (row["peerId"] as? NSNumber)?.int64Value ?? 0
        let message = (row["messageId"] as? NSNumber)?.int64Value ?? 0
        return "\(kind):\(peer):\(message)"
    }

    private static func fallbackName(_ row: [String: Any]) -> String {
        let kind = (row["peerKind"] as? NSNumber)?.int32Value ?? -1
        let id = (row["peerId"] as? NSNumber)?.int64Value ?? 0
        return "\(kind == 3 ? "Канал" : kind == 0 ? "Собеседник" : "Группа") #\(id)"
    }

    private func decorate(_ page: [[String: Any]], accountId: Int64,
                          completion: @escaping ([[String: Any]]) -> Void) {
        guard !page.isEmpty else { completion(page); return }
        // Only identity metadata crosses this bridge; no archived message text.
        let ids = page.map { entry -> [String: Any] in
            var row: [String: Any] = [:]
            for key in ["peerKind", "peerId", "messageId", "senderId", "senderKind", "sentAt"] {
                row[key] = entry[key]
            }
            return row
        }
        let request: [AnyHashable: Any] = ["accountId": NSNumber(value: accountId), "items": ids]
        goldgramResolveNativeMetadata(request) { response in
            let answer = response as NSDictionary
            let metadata = answer["items"] as? [[String: Any]] ?? []
            var byIdentity: [String: [String: Any]] = [:]
            for row in metadata { byIdentity[Self.key(row)] = row }
            completion(page.map { entry in
                var row = entry
                if let extra = byIdentity[Self.key(entry)] {
                    for key in ["peerName", "channelId", "channelName", "linkedPeerKind", "linkedPeerId", "senderName", "sentAt"] {
                        if let value = extra[key] { row[key] = value }
                    }
                }
                return row
            })
        }
    }

    @objc private func didChangeChannelFilter(_ control: UISegmentedControl) {
        channelDisplayFilter = control.selectedSegmentIndex
        rebuildDisplayItems()
        tableView.reloadData()
    }

    private func rebuildDisplayItems() {
        if sources == nil {
            displayItems = GoldgramArchiveGrouping.folders(items, category: category)
        } else if category == 2 && channelDisplayFilter != 0 {
            // Filter the displayed page only: never rewrite SQLite or cursors.
            let target: Int32 = channelDisplayFilter == 1 ? 3 : 2
            displayItems = items.filter {
                ($0["peerKind"] as? NSNumber)?.int32Value == target
            }
        } else {
            displayItems = items
        }
    }


    // Capture the real visible row immediately before applying an async result,
    // never the position at request time. The paging/status row is not an anchor.
    private struct ViewportAnchor {
        let key: String
        let row: Int
        let delta: CGFloat
    }

    private func viewportKey(_ row: [String: Any]) -> String {
        if sources == nil && !isLocalSearch {
            return row["folderKey"] as? String ?? Self.key(row)
        }
        return Self.key(row)
    }

    private func captureViewport() -> ViewportAnchor? {
        guard !displayItems.isEmpty, isViewLoaded, view.window != nil else { return nil }
        let visible = (tableView.indexPathsForVisibleRows ?? []).sorted()
        guard let index = visible.first(where: { displayItems.indices.contains($0.row) })
                ?? (visible.isEmpty ? nil : IndexPath(row: displayItems.count - 1, section: 0)) else { return nil }
        return ViewportAnchor(key: viewportKey(displayItems[index.row]), row: index.row,
                              delta: tableView.rectForRow(at: index).minY - tableView.contentOffset.y)
    }

    private func reloadKeepingViewport(_ anchor: ViewportAnchor?) {
        guard let anchor,
              let row = GoldgramArchiveViewportPolicy.restoredRow(key: anchor.key, previousIndex: anchor.row,
                    keys: displayItems.map { viewportKey($0) }) else {
            tableView.reloadData()
            return
        }
        UIView.performWithoutAnimation {
            tableView.reloadData()
            tableView.layoutIfNeeded()
            let index = IndexPath(row: row, section: 0)
            if tableView.indexPathsForVisibleRows?.contains(index) != true {
                tableView.scrollToRow(at: index, at: .top, animated: false)
                tableView.layoutIfNeeded()
            }
            let minY = -tableView.adjustedContentInset.top
            let maxY = max(minY, tableView.contentSize.height - tableView.bounds.height + tableView.adjustedContentInset.bottom)
            let desired = tableView.rectForRow(at: index).minY - anchor.delta
            let bounded = min(maxY, max(minY, desired))
            if abs(tableView.contentOffset.y - bounded) > 0.5 {
                tableView.setContentOffset(CGPoint(x: tableView.contentOffset.x, y: bounded), animated: false)
            }
        }
    }

    private var canAutoRefreshArchive: Bool {
        GoldgramArchiveViewportPolicy.allowsLiveReset(paged: hasLoadedAdditionalPage,
            interacting: tableView.isTracking || tableView.isDragging || tableView.isDecelerating,
            distanceFromTop: Double(tableView.contentOffset.y + tableView.adjustedContentInset.top))
    }

    private func setPendingLiveRefresh(_ pending: Bool) {
        guard pendingLiveRefresh != pending else { return }
        pendingLiveRefresh = pending
        let button = navigationItem.rightBarButtonItems?.last
        button?.image = UIImage(systemName: pending ? "arrow.clockwise.circle.fill" : "arrow.clockwise")
        button?.accessibilityLabel = pending ? "Есть новые записи — обновить архив" : "Обновить архив"
    }

    private func load(reset: Bool, live: Bool = false) {
        if isLocalSearch { loadArchiveSearch(reset: reset); return }
        if reset {
            generation += 1
            // Keep the previous (account-scoped) first paint visible until the
            // new SQLite result is ready. Never show old data after account swap.
            inFlight = false
            if items.isEmpty { status = "Загрузка истории…" }
        }
        guard !inFlight else { return }
        guard let active = GoldgramArchiveReader.activeAccountId()?.int64Value, active > 0 else {
            items = []; displayItems = []; hasMore = false
            status = "Активный Telegram-аккаунт не определён"
            tableView.reloadData(); return
        }
        if let boundAccount, boundAccount != active {
            items = []; displayItems = []; hasMore = false
            status = "Аккаунт изменён — откройте архив заново"
            tableView.reloadData(); return
        }
        boundAccount = active
        guard reset || items.count <= 5000 else { hasMore = false; return }
        if !reset { hasLoadedAdditionalPage = true }
        inFlight = true
        let callGeneration = generation
        let startOffset = reset ? 0 : items.count
        let first = sources?.first
        let request: NSDictionary = [
            "accountId": NSNumber(value: active), "category": NSNumber(value: category),
            "mode": sources == nil ? "dialogs" : (category == 2 || category == 3 || category == 4) ? "combined" : "messages",
            "peerId": first?["peerId"] ?? NSNumber(value: 0),
            "peerKind": first?["peerKind"] ?? NSNumber(value: -1),
            "sources": sources ?? [],
            "offset": NSNumber(value: startOffset), "limit": NSNumber(value: 30)
        ]
        GoldgramArchiveReader.query(request) { [weak self] answer in
            guard let self, self.generation == callGeneration else { return }
            guard GoldgramArchiveReader.activeAccountId()?.int64Value == active else {
                self.inFlight = false
                self.items = []; self.displayItems = []; self.hasMore = false
                self.status = "Аккаунт изменён — откройте архив заново"
                self.tableView.reloadData()
                return
            }
            self.inFlight = false
            let code = answer["status"] as? String ?? ""
            // The reader may have moved down while this Live query was running.
            if live && code == "ok" && !self.canAutoRefreshArchive {
                self.setPendingLiveRefresh(true)
                return
            }
            guard code == "ok" else {
                // A transient locked SQLite must not erase previously rendered
                // information. A real absent archive does reset its view.
                let anchor = code == "no_archive" ? nil : self.captureViewport()
                if code == "no_archive" {
                    self.items = []; self.displayItems = []; self.hasMore = false
                    if self.sources == nil {
                        Self.fastFolderCache.removeObject(forKey: self.folderCacheKey(active))
                    }
                }
                self.status = code == "no_archive" ? "Локальный архив ещё не создан" :
                    code == "account_changed" ? "Аккаунт изменён" : "Не удалось прочитать SQLite-архив"
                self.reloadKeepingViewport(anchor)
                return
            }
            let page = answer["items"] as? [[String: Any]] ?? []
            // First paint does NOT wait for Telegram metadata or usernames.
            // Existing peer names are merged in when the native resolver replies.
            let anchor = reset ? nil : self.captureViewport()
            if reset {
                self.items = page
                self.hasLoadedAdditionalPage = false
                self.setPendingLiveRefresh(false)
            } else {
                self.items.append(contentsOf: page)
            }
            self.rebuildDisplayItems()
            self.hasMore = (answer["hasMore"] as? Bool ?? false) && self.items.count <= 5000
            self.status = "Записей пока нет"
            self.reloadKeepingViewport(anchor)
            if self.sources == nil, reset {
                Self.fastFolderCache.setObject(self.items as NSArray,
                                               forKey: self.folderCacheKey(active))
            }
            self.decorate(page, accountId: active) { [weak self] enriched in
                guard let self, self.generation == callGeneration,
                      GoldgramArchiveReader.activeAccountId()?.int64Value == active else { return }
                let anchor = self.captureViewport()
                // A second page can load while metadata is in flight. Only
                // decorate matching identities; never append or re-order rows.
                for (index, row) in enriched.enumerated() {
                    let slot = startOffset + index
                    guard self.items.indices.contains(slot),
                          Self.key(self.items[slot]) == Self.key(row) else { continue }
                    self.items[slot] = row
                }
                self.rebuildDisplayItems()
                if self.sources == nil, reset {
                    Self.fastFolderCache.setObject(self.items as NSArray,
                                                   forKey: self.folderCacheKey(active))
                }
                self.reloadKeepingViewport(anchor)
            }
        }
    }

    public override func tableView(_ tableView: UITableView, numberOfRowsInSection section: Int) -> Int {
        max(1, displayItems.count + (hasMore ? 1 : 0))
    }

    public override func tableView(_ tableView: UITableView, cellForRowAt indexPath: IndexPath) -> UITableViewCell {
        let cell = UITableViewCell(style: .subtitle, reuseIdentifier: nil)
        cell.textLabel?.numberOfLines = 6
        cell.detailTextLabel?.numberOfLines = 5
        cell.detailTextLabel?.textColor = .secondaryLabel
        archiveAppearance.applyCell(cell)
        if displayItems.indices.contains(indexPath.row) {
            let entry = displayItems[indexPath.row]
            if sources == nil && !isLocalSearch {
                cell.textLabel?.text = entry["displayName"] as? String
                archiveAppearance.icon(category == 3 ? "trash" : category == 4 ? "square.and.pencil" : category == 2 ? "bubble.left.and.bubble.right" : "person.crop.circle", on: cell)
                if category == 3 {
                    let last = (entry["lastEventAt"] as? NSNumber)?.int64Value ?? 0
                    let time = last > 0 ? dateFormatter.string(from: Date(timeIntervalSince1970: Double(last) / 1000)) : "Время неизвестно"
                    cell.detailTextLabel?.text = "\((entry["messageCount"] as? NSNumber)?.intValue ?? 0) удалено · \(time)"
                } else {
                    cell.detailTextLabel?.text = category == 2 ? "Публикации и обсуждение" :
                        "Сохранённых записей: \((entry["messageCount"] as? NSNumber)?.intValue ?? 0)"
                }
            } else {
                let original = entry["originalText"] as? String
                let latest = entry["latestText"] as? String
                let sender = entry["senderName"] as? String ??
                    (entry["senderId"] as? NSNumber).map { "Автор #\($0.int64Value)" } ?? "Автор неизвестен"
                let sent = (entry["sentAt"] as? NSNumber)?.int64Value ?? 0
                let date = sent > 0 ? dateFormatter.string(from: Date(timeIntervalSince1970: Double(sent) / 1000)) : "Время отправки неизвестно"
                let removed = (entry["deleted"] as? NSNumber)?.boolValue == true
                let edited = (entry["edited"] as? NSNumber)?.boolValue == true
                let state = removed ? (edited ? "Удалено · изменено" : "Удалено") : "Изменено"
                archiveAppearance.icon(removed ? "trash" : "square.and.pencil", on: cell)
                let kind = (entry["peerKind"] as? NSNumber)?.int32Value ?? -1
                let location = kind == 3 ? "Публикация" : (entry["channelId"] as? NSNumber) != nil ? "Обсуждение" : "Сообщение"
                let receiptOnly = removed && original == nil && (latest == nil || latest == "[Содержимое не было получено]")
                let body = receiptOnly ? "Получено только уведомление об удалении" : (removed ? latest ?? original : original ?? latest) ?? "Содержимое недоступно"
                let matched = isLocalSearch ? entry["matchedText"] as? String : nil
                cell.textLabel?.text = "\(sender) · \(date)\n\(matched ?? body)"
                var details = ["\(state) · \(location)", entry["peerName"] as? String ?? Self.fallbackName(entry)]
                if let matched, matched != body { details.append("Совпадение в сохранённой версии") }
                if let deletedAt = (entry["deletedAt"] as? NSNumber)?.int64Value, removed {
                    details.append("Удаление замечено: \(dateFormatter.string(from: Date(timeIntervalSince1970: Double(deletedAt) / 1000)))")
                }
                if !removed, original == nil { details.append("Оригинал не получен · показана сохранённая редакция") }
                if !removed, original != nil, let latest, latest != original { details.append("Редакция: \(latest)") }
                cell.detailTextLabel?.text = details.joined(separator: "\n")
            }
            cell.selectionStyle = .default
            cell.accessoryType = .disclosureIndicator
        } else if hasMore {
            cell.textLabel?.text = "Загрузить ещё"
            cell.detailTextLabel?.text = "Ещё записи архива"
            archiveAppearance.icon("chevron.down.circle", on: cell)
        } else {
            cell.textLabel?.text = status
            cell.detailTextLabel?.text = "Локальная история текущего аккаунта"
            cell.selectionStyle = .none
        }
        return cell
    }

    // Inspect a single archived message without including its text or IDs in the report.
    public override func tableView(_ tableView: UITableView,
        contextMenuConfigurationForRowAt indexPath: IndexPath, point: CGPoint) -> UIContextMenuConfiguration? {
        guard (sources != nil || isLocalSearch), displayItems.indices.contains(indexPath.row),
              GoldgramArchiveReader.activeAccountId()?.int64Value == boundAccount else { return nil }
        let entry = displayItems[indexPath.row]
        let author = archiveAuthor(entry)
        return UIContextMenuConfiguration(identifier: nil, previewProvider: nil) { _ in
            let count = (entry["revisionCount"] as? NSNumber)?.intValue ?? 0
            var actions: [UIMenuElement] = [
                UIAction(title: "Вся история редакций (\(count))",
                         image: UIImage(systemName: "text.book.closed")) { [weak self] _ in
                    self?.showRevisionHistory(entry)
                },
                UIAction(title: "Сравнить редакции",
                         image: UIImage(systemName: "arrow.left.arrow.right")) { [weak self] _ in
                    self?.showRevisionHistory(entry, compare: true)
                },
                UIAction(title: "Маршрут оригинала") { [weak self] _ in
                    self?.showTrace(entry)
                }
            ]
            if let author {
                actions.append(UIAction(title: "Поиск по этому автору",
                    image: UIImage(systemName: "person.crop.circle")) { [weak self] _ in
                    self?.filterArchiveAuthor(author)
                })
            }
            return UIMenu(children: actions)
        }
    }

    private func showRevisionHistory(_ entry: [String: Any], compare: Bool = false) {
        guard let account = GoldgramArchiveReader.activeAccountId()?.int64Value,
              account == boundAccount,
              let kind = (entry["peerKind"] as? NSNumber)?.int32Value,
              let peer = (entry["peerId"] as? NSNumber)?.int64Value,
              let id = (entry["messageId"] as? NSNumber)?.int32Value else { return }
        GoldgramHistoryStore.readPhone8RevisionHistory(
            accountId: account, peerKind: kind, peerId: peer, messageId: id
        ) { [weak self] revisions in
            guard let self, self.boundAccount == account,
                  GoldgramArchiveReader.activeAccountId()?.int64Value == account else { return }
            let confirmed = (entry["originalObserved"] as? NSNumber)?.boolValue == true
            let lines: [String] = revisions.map { version in
                let n = (version["index"] as? NSNumber)?.intValue ?? 0
                let body = (version["text"] as? String) ?? ""
                let matchesOriginal = n == 0 && confirmed && body == (entry["originalText"] as? String)
                let label = matchesOriginal ? "Оригинал" : n == 0 ? "Первая сохранённая версия" : "Редакция \(n)"
                let date = (version["edited"] as? NSNumber).map {
                    self.dateFormatter.string(from: Date(timeIntervalSince1970:
                        Double($0.int64Value) / 1000))
                }
                return label + (date.map { " · " + $0 } ?? "") +
                    "\n" + ((version["text"] as? String) ?? "")
            }
            let controller = UIViewController()
            controller.title = compare ? "Сравнение редакций" : "История редакций"
            controller.view.backgroundColor = .systemBackground
            self.archiveAppearance.apply(controller)
            let text = UITextView(frame: .zero)
            if self.archiveAppearance.enabled {
                text.backgroundColor = self.archiveAppearance.color("background", .systemBackground)
                text.textColor = self.archiveAppearance.color("text", .label)
            }
            text.isEditable = false
            text.isSelectable = true
            text.font = UIFont.preferredFont(forTextStyle: .body)
            if compare {
                text.attributedText = Self.revisionComparison(entry: entry, revisions: revisions,
                    dateFormatter: self.dateFormatter)
            } else {
                text.text = lines.isEmpty ? "История пока недоступна" :
                    lines.joined(separator: "\n\n— — —\n\n")
            }
            text.translatesAutoresizingMaskIntoConstraints = false
            controller.view.addSubview(text)
            NSLayoutConstraint.activate([
                text.topAnchor.constraint(equalTo: controller.view.safeAreaLayoutGuide.topAnchor),
                text.bottomAnchor.constraint(equalTo: controller.view.bottomAnchor),
                text.leadingAnchor.constraint(equalTo: controller.view.leadingAnchor),
                text.trailingAnchor.constraint(equalTo: controller.view.trailingAnchor)
            ])
            self.preserveListOnNextAppearance = true
            self.navigationController?.pushViewController(controller, animated: true)
        }
    }


    // Word/whitespace runs and individual punctuation/graphemes preserve the
    // full source strings; bound expensive diff work for unusually long posts.
    private static func revisionTokens(_ text: String) -> [String] {
        var result: [String] = []
        var run = ""
        var lastKind = 0
        for character in text {
            let kind = character.isWhitespace ? 1 :
                (character.isLetter || character.isNumber || character == "_") ? 2 : 0
            if kind == 0 || kind != lastKind {
                if !run.isEmpty { result.append(run); run = "" }
            }
            if kind == 0 { result.append(String(character)) }
            else { run.append(character) }
            lastKind = kind
        }
        if !run.isEmpty { result.append(run) }
        return result
    }

    private static func revisionComparison(entry: [String: Any], revisions: [[String: Any]],
                                           dateFormatter: DateFormatter) -> NSAttributedString {
        let result = NSMutableAttributedString(string: "")
        let base: [NSAttributedString.Key: Any] = [.font: UIFont.preferredFont(forTextStyle: .body),
                                                  .foregroundColor: UIColor.label]
        func append(_ value: String, _ attributes: [NSAttributedString.Key: Any]? = nil) {
            result.append(NSAttributedString(string: value, attributes: attributes ?? base))
        }
        var heading = base
        heading[.font] = UIFont.preferredFont(forTextStyle: .headline)
        var removed = base
        removed[.foregroundColor] = UIColor.systemRed
        removed[.strikethroughStyle] = NSUnderlineStyle.single.rawValue
        removed[.backgroundColor] = UIColor.systemRed.withAlphaComponent(0.10)
        var added = base
        added[.foregroundColor] = UIColor.systemGreen
        added[.underlineStyle] = NSUnderlineStyle.single.rawValue
        added[.backgroundColor] = UIColor.systemGreen.withAlphaComponent(0.10)
        append("Удалено", removed)
        append("   ")
        append("Добавлено", added)
        append("\nСравниваются только сохранённые версии; пропущенные изменения не восстанавливаются.\n\n")
        let original = (entry["originalObserved"] as? NSNumber)?.boolValue == true
            ? entry["originalText"] as? String : nil
        var previous: String?
        if let original, original != "[Содержимое не было получено]" {
            append("Оригинал\n", heading); append(original + "\n\n"); previous = original
        } else {
            append("Оригинал не получен\n\n", heading)
        }
        var displayed = 0
        var stopped = false
        for version in revisions {
            guard let body = version["text"] as? String,
                  body != "[Содержимое не было получено]" else { continue }
            let index = (version["index"] as? NSNumber)?.intValue ?? 0
            if index == 0 && previous == body { continue }
            if displayed >= 40 || result.length > 120000 {
                stopped = true; break
            }
            displayed += 1
            let date = (version["edited"] as? NSNumber).map {
                dateFormatter.string(from: Date(timeIntervalSince1970: Double($0.int64Value) / 1000))
            }
            let label = index == 0 ? "Первая сохранённая версия" : "Редакция \(index)"
            append(label + (date.map { " · " + $0 } ?? "") + "\n", heading)
            if let old = previous {
                if old == body {
                    append("Текст не изменился\n")
                    append(body)
                } else if old.utf16.count <= 8000 && body.utf16.count <= 8000 {
                    let before = revisionTokens(old), after = revisionTokens(body)
                    if before.count <= 500 && after.count <= 500 {
                        let diff = after.difference(from: before)
                        var removals = Set<Int>(), insertions = Set<Int>()
                        for change in diff {
                            switch change {
                            case let .remove(offset, _, _): removals.insert(offset)
                            case let .insert(offset, _, _): insertions.insert(offset)
                            }
                        }
                        append("Было\n", heading)
                        for (i, token) in before.enumerated() { append(token, removals.contains(i) ? removed : base) }
                        append("\nСтало\n", heading)
                        for (i, token) in after.enumerated() { append(token, insertions.contains(i) ? added : base) }
                    } else {
                        append("Длинная версия — показан текст без подсветки.\n")
                        append("Было\n", heading); append(old)
                        append("\nСтало\n", heading); append(body)
                    }
                } else {
                    append("Длинная версия — показан текст без подсветки.\n")
                    append("Было\n", heading); append(old)
                    append("\nСтало\n", heading); append(body)
                }
            } else {
                append("Нет предыдущего сохранённого текста для сравнения.\n")
                append(body)
            }
            append("\n\n— — —\n\n")
            previous = body
        }
        if displayed == 0 { append(original == nil ? "История пока недоступна" : "Других сохранённых версий нет") }
        if stopped || revisions.count >= 250 {
            append("Показана ограниченная часть сравнения. Другие доступные версии — в «Вся история редакций» (до 250).")
        }
        return result
    }

    private func showTrace(_ entry: [String: Any]) {
        guard let peer = Self.tracePeer(entry),
              let id = (entry["messageId"] as? NSNumber)?.int32Value,
              let account = GoldgramArchiveReader.activeAccountId()?.int64Value else { return }
        let rows = UserDefaults.standard.array(forKey: Self.tracePrefix + String(account)) as? [[String: Any]] ?? []
        let key = "\(peer):\(id)"
        let stages = rows.first(where: { ($0["key"] as? String) == key })?["stages"] as? [String] ?? []
        let descriptions: [String: String] = [
            "newApiReceived": "Оригинальное событие получено из Telegram API",
            "newPtsAccepted": "Новое сообщение прошло PTS",
            "newPtsStale": "Новое сообщение пришло со старым PTS",
            "newPtsGap": "При новом сообщении разрыв PTS",
            "newChannelStateUnknown": "Нет состояния группы обсуждения",
            "originalEligible": "Получен подтверждённый оригинал",
            "originalQueued": "Оригинал передан в очередь SQLite",
            "editApiReceived": "Редакция получена из Telegram API",
            "editPtsAccepted": "Редакция прошла PTS",
            "editPtsStale": "Редакция пришла со старым PTS",
            "editPtsGap": "При редакции разрыв PTS",
            "postboxUnedited": "Postbox видел неотредактированную версию",
            "postboxEdited": "Postbox видел изменённую версию",
            "postboxCaptureEnabled": "Сохранение в Postbox включено",
            "sqlOriginalLookupAttempt": "Прочитать оригинал из SQLite пытались",
            "sqlOriginalLookupHit": "SQLite вернула оригинал",
            "inlineKnown": "Встроенная история распознала оригинал",
            "inlineMissing": "Встроенная история не знает оригинала"
        ]
        let hasOriginal = (entry["originalObserved"] as? NSNumber)?.boolValue == true
            && (entry["originalText"] as? String) != nil
        let count = (entry["revisionCount"] as? NSNumber)?.intValue ?? 0
        let body = stages.isEmpty ? "Нет следов после начала адресного теста. Сообщение могло появиться раньше или вне выбранной группы."
            : stages.map { "• " + (descriptions[$0] ?? $0) }.joined(separator: "\n")
        // Read extension events through authenticated shared Postbox, not
        // UserDefaults.standard (which differs between the two processes).
        goldgramResolveNativeMetadata([
            "action": "notification_trace_read",
            "accountId": NSNumber(value: account), "items": [entry]
        ]) { [weak self] response in
            guard let self else { return }
            let details = response as NSDictionary
            let ext = details["stages"] as? [String] ?? []
            let extNames: [String: String] = [
                "extensionPushPolled": "Получено уведомление; начата проверка Telegram",
                "extensionPostboxMissing": "NotificationService: сообщение не найдено в Postbox",
                "extensionPostboxEdited": "NotificationService: найдена уже изменённая версия",
                "extensionPostboxUnedited": "NotificationService: найдена версия без метки правки",
                "extensionOriginalEligible": "NotificationService: подлинный оригинал подтверждён",
                "extensionOriginalQueued": "NotificationService: оригинал поставлен в очередь",
                "extensionQueueRejected": "NotificationService: не удалось поставить оригинал в очередь",
                "extensionCaptureDisabled": "NotificationService: захват не разрешён",
                "extensionOriginalIneligible": "NotificationService: содержимое не подходит для захвата"
            ]
            let extensionResult = ext.isEmpty
                ? "Нет данных о работе NotificationService для этого сообщения. Это НЕ доказывает отсутствие уведомления."
                : ext.map { "• " + (extNames[$0] ?? $0) }.joined(separator: "\n")
            let report = "SQLite: оригинал \(hasOriginal ? "ЕСТЬ" : "ОТСУТСТВУЕТ"), сохранённых версий: \(count).\n\nОсновное приложение:\n" + body
                + "\n\nNotificationService:\n" + extensionResult
            let alert = UIAlertController(title: "Маршрут оригинала", message: report, preferredStyle: .alert)
            alert.addAction(UIAlertAction(title: "Закрыть", style: .default))
            self.present(alert, animated: true)
        }
    }

    private static func purgeRetained(_ items: [[String: Any]], account: NSNumber, offset: Int = 0, completion: @escaping (Bool) -> Void) {
        // #233: 200 IDs per Postbox transaction vs 50 (5000 -> 25
        // requests instead of 100), still bounded below the 5s watchdog.
        let end = min(offset + 200, items.count)
        let page = Array(items[offset..<end])
        let request: [AnyHashable: Any] = ["action": "purge_retained", "accountId": account,
            "items": page, "clearMedia": end == items.count]
        goldgramResolveNativeMetadata(request) { answer in
            let response = answer as NSDictionary
            guard response["status"] as? String == "ok" else { completion(false); return }
            if end == items.count { completion(true) }
            else { purgeRetained(items, account: account, offset: end, completion: completion) }
        }
    }

    private final class CleanupCenter: UITableViewController {
        let account: NSNumber
        private lazy var appearance = GoldgramArchiveAppearance()
        init(account: NSNumber) {
            self.account = account
            super.init(style: .insetGrouped)
            title = "Очистка архива"
        }
        required init?(coder: NSCoder) { fatalError("init(coder:) has not been implemented") }
        override func viewDidLoad() {
            super.viewDidLoad()
            tableView.backgroundColor = .systemGroupedBackground
            tableView.tintColor = .systemOrange
            tableView.rowHeight = UITableView.automaticDimension
            tableView.estimatedRowHeight = 58
            appearance.applyTable(self)
        }
        override func viewWillAppear(_ animated: Bool) {
            super.viewWillAppear(animated)
            tableView.reloadData()
        }
        @objc func closeCenter() { dismiss(animated: true) }
        private var accountOK: Bool {
            GoldgramArchiveReader.activeAccountId()?.int64Value == account.int64Value
        }
        override func numberOfSections(in tableView: UITableView) -> Int { 6 }
        override func tableView(_ tableView: UITableView, numberOfRowsInSection section: Int) -> Int {
            (1...4).contains(section) ? 2 : 1
        }
        override func tableView(_ tableView: UITableView, titleForHeaderInSection section: Int) -> String? {
            ["Безопасность", "Возрастная автоочистка · группы и каналы", "Возрастная автоочистка · личные", "Ручная очистка", "Прежние таймеры", "Полная очистка"][section]
        }
        override func tableView(_ tableView: UITableView, titleForFooterInSection section: Int) -> String? {
            switch section {
            case 0: return accountOK ? "Только локальный журнал Swiftgram. Collector iPhone 8 и сообщения Telegram не затрагиваются." : "Аккаунт изменён. Вернитесь назад и откройте раздел снова."
            case 1: return "Возраст считается с момента события в журнале, не с даты отправки. Личные чаты не затрагиваются. Свежие, смешанные и неоднозначные записи сохраняются. Снимки Postbox и базовые оригиналы не очищаются."
            case 2: return "Отдельные сроки только для личных чатов. По умолчанию выключены. Свежие и неоднозначные записи сохраняются."
            case 3: return "Удаляются все записи выбранной категории, включая свежие и личные. Требуется подтверждение."
            case 4: return "Прежний режим: полная очистка категории по интервалу, включая личные и свежие. Отключает обе возрастные настройки этой категории."
            default: return "Необратимое удаление всего локального архива текущего аккаунта."
            }
        }
        override func tableView(_ tableView: UITableView, cellForRowAt indexPath: IndexPath) -> UITableViewCell {
            let cell = UITableViewCell(style: .value1, reuseIdentifier: nil)
            cell.textLabel?.font = .preferredFont(forTextStyle: .body)
            cell.textLabel?.adjustsFontForContentSizeCategory = true
            cell.textLabel?.numberOfLines = 0
            cell.detailTextLabel?.adjustsFontForContentSizeCategory = true
            cell.backgroundColor = .secondarySystemGroupedBackground
            let category = (indexPath.row == 0 ? 1 : 3) + (indexPath.section == 2 ? 10 : 0)
            let name = category % 10 == 1 ? "Изменённые" : "Удалённые"
            let section = indexPath.section
            let symbol: String
            let color: UIColor
            switch section {
            case 0:
                cell.textLabel?.text = accountOK ? "Локальный архив" : "Аккаунт изменён"
                symbol = "shield.checkered"; color = .systemGreen
            case 1, 2:
                cell.textLabel?.text = name
                if accountOK {
                    cell.detailTextLabel?.text = GoldgramArchiveScreen.ageLabel(GoldgramArchiveReader.ageRetention(forAccount: account, category: category))
                }
                symbol = "hourglass"; color = .systemOrange
            case 3:
                cell.textLabel?.text = name
                symbol = category == 1 ? "square.and.pencil" : "trash"; color = .systemRed
            case 4:
                cell.textLabel?.text = name
                if accountOK {
                    cell.detailTextLabel?.text = GoldgramArchiveScreen.retentionLabel(GoldgramArchiveReader.journalRetention(forAccount: account, category: category))
                }
                symbol = "clock"; color = .systemOrange
            default:
                cell.textLabel?.text = "Очистить весь архив"
                symbol = "trash.slash"; color = .systemRed
            }
            cell.imageView?.image = UIImage(systemName: symbol)
            cell.imageView?.tintColor = color
            cell.textLabel?.textColor = section == 3 || section == 5 ? .systemRed : .label
            appearance.applyCell(cell)
            if appearance.enabled && (section == 3 || section == 5) {
                cell.textLabel?.textColor = appearance.color("danger", .systemRed)
                cell.imageView?.tintColor = appearance.color("danger", .systemRed)
            }
            let enabled = accountOK && section != 0
            cell.selectionStyle = enabled ? .default : .none
            cell.accessoryType = enabled ? .disclosureIndicator : .none
            cell.isUserInteractionEnabled = enabled
            return cell
        }
        override func tableView(_ tableView: UITableView, didSelectRowAt indexPath: IndexPath) {
            tableView.deselectRow(at: indexPath, animated: true)
            guard accountOK, presentedViewController == nil else { tableView.reloadData(); return }
            let category = (indexPath.row == 0 ? 1 : 3) + (indexPath.section == 2 ? 10 : 0)
            switch indexPath.section {
            case 1, 2: GoldgramArchiveScreen.presentRetentionPicker(from: self, account: account, category: category, ageBased: true)
            case 3: GoldgramArchiveScreen.confirmClearJournal(from: self, account: account, category: category)
            case 4: GoldgramArchiveScreen.presentRetentionPicker(from: self, account: account, category: category)
            case 5: GoldgramArchiveScreen.presentClearAllHistory(from: self, account: account)
            default: break
            }
        }
    }

    private final class LegacyTimerScreen: UITableViewController {
        let account: NSNumber
        private lazy var appearance = GoldgramArchiveAppearance()
        let category: Int
        private let hours = [0, 12, 24, 48, 72, 168]
        private let ageBased: Bool
        private var choices: [Int] { ageBased ? [0] + Array(stride(from: 12, through: 120, by: 12)) : hours }
        private var currentHours: Int {
            ageBased ? GoldgramArchiveReader.ageRetention(forAccount: account, category: category) : GoldgramArchiveReader.journalRetention(forAccount: account, category: category)
        }
        init(account: NSNumber, category: Int, ageBased: Bool = false) {
            self.account = account; self.category = category; self.ageBased = ageBased
            super.init(style: .insetGrouped)
            title = (category >= 10 ? "Личные · " : "") + (category % 10 == 1 ? "Изменённые" : "Удалённые")
        }
        required init?(coder: NSCoder) { fatalError("init(coder:) has not been implemented") }
        override func viewDidLoad() {
            super.viewDidLoad()
            tableView.tintColor = .systemOrange
            appearance.applyTable(self)
        }
        private var accountOK: Bool {
            GoldgramArchiveReader.activeAccountId()?.int64Value == account.int64Value
        }
        override func tableView(_ tableView: UITableView, numberOfRowsInSection section: Int) -> Int { choices.count }
        override func tableView(_ tableView: UITableView, titleForHeaderInSection section: Int) -> String? { ageBased ? "Удалять записи старше" : "Прежний режим полной очистки" }
        override func tableView(_ tableView: UITableView, titleForFooterInSection section: Int) -> String? {
            ageBased ? "Обработка старого журнала пакетами до 24 записей каждые 15 секунд при открытом приложении и доступном хранилище; при отсутствии старых записей — раз в 5 минут. Возраст события, не отправки. Снимки Postbox не удаляются." : "По истечении интервала удаляются ВСЕ записи этой категории, включая свежие и личные. Очистка выполняется, когда Swiftgram может работать. Это не возрастная очистка."
        }
        override func tableView(_ tableView: UITableView, cellForRowAt indexPath: IndexPath) -> UITableViewCell {
            let cell = UITableViewCell(style: .default, reuseIdentifier: nil)
            let value = choices[indexPath.row]
            appearance.applyCell(cell)
            cell.textLabel?.text = ageBased ? GoldgramArchiveScreen.ageLabel(value) : GoldgramArchiveScreen.retentionLabel(value)
            cell.accessoryType = accountOK && currentHours == value ? .checkmark : .none
            cell.isUserInteractionEnabled = accountOK
            return cell
        }
        override func tableView(_ tableView: UITableView, didSelectRowAt indexPath: IndexPath) {
            tableView.deselectRow(at: indexPath, animated: true)
            guard accountOK, presentedViewController == nil else { tableView.reloadData(); return }
            let value = choices[indexPath.row]
            guard value != currentHours else { return }
            if value == 0 { apply(value); return }
            let message = ageBased
                ? "Удалять записи журнала старше \(value) ч только из \(category >= 10 ? "личных чатов" : "групп и каналов"). Свежие записи сохраняются. Прежний таймер этой категории будет отключён. Первый проход возможен сразу."
                : "Каждые \(GoldgramArchiveScreen.retentionLabel(value)) будут удаляться все записи выбранной категории, включая свежие и личные. Обе возрастные настройки этой категории будут отключены."
            let alert = UIAlertController(title: ageBased ? "Включить возрастную очистку?" : "Включить полную очистку?", message: message, preferredStyle: .alert)
            alert.addAction(UIAlertAction(title: "Отмена", style: .cancel))
            alert.addAction(UIAlertAction(title: "Включить", style: .destructive) { [weak self] _ in self?.apply(value) })
            present(alert, animated: true)
        }
        private func apply(_ value: Int) {
            guard accountOK else { tableView.reloadData(); return }
            if ageBased {
                GoldgramArchiveReader.setAgeRetention(forAccount: account, category: category, hours: value)
            } else {
                GoldgramArchiveReader.setJournalRetention(forAccount: account, category: category, hours: value)
            }
            tableView.reloadData()
        }
    }

    @objc(presentClearHistoryFromController:)
    public static func presentClearHistory(from controller: UIViewController) {
        guard let account = GoldgramArchiveReader.activeAccountId(),
              controller.presentedViewController == nil else { return }
        let screen = CleanupCenter(account: account)
        if let navigation = controller.navigationController, navigation.topViewController === controller {
            navigation.pushViewController(screen, animated: true)
        } else {
            screen.navigationItem.leftBarButtonItem = UIBarButtonItem(barButtonSystemItem: .close, target: screen, action: #selector(CleanupCenter.closeCenter))
            let navigation = UINavigationController(rootViewController: screen)
            navigation.modalPresentationStyle = .fullScreen
            controller.present(navigation, animated: true)
        }
    }

    private static func retentionLabel(_ hours: Int) -> String {
        switch hours {
        case 12: return "12 часов"
        case 24: return "1 день"
        case 48: return "2 дня"
        case 72: return "3 дня"
        case 168: return "1 неделя"
        default: return "Никогда"
        }
    }

    private static func ageLabel(_ hours: Int) -> String { hours == 0 ? "Никогда" : "\(hours) ч" }

    private static func presentRetentionPicker(from controller: UIViewController,
                                               account: NSNumber, category: Int, ageBased: Bool = false) {
        guard GoldgramArchiveReader.activeAccountId()?.int64Value == account.int64Value,
              let navigation = controller.navigationController,
              navigation.topViewController === controller else { return }
        navigation.pushViewController(LegacyTimerScreen(account: account, category: category, ageBased: ageBased), animated: true)
    }

    private static func confirmClearJournal(from controller: UIViewController,
                                            account: NSNumber, category: Int) {
        let name = category == 1 ? "изменённых" : "удалённых"
        let alert = UIAlertController(
            title: "Очистить журнал \(name)?",
            message: "Удалятся все локальные записи этой категории текущего аккаунта. Данные другой категории, Collector iPhone 8 и Telegram останутся.",
            preferredStyle: .alert)
        alert.addAction(UIAlertAction(title: "Отмена", style: .cancel))
        alert.addAction(UIAlertAction(title: "Удалить", style: .destructive) { [weak controller] _ in
            GoldgramArchiveReader.clearJournal(forAccount: account, category: category) { response in
                guard let controller else { return }
                let ok = response["status"] as? String == "ok"
                if ok { fastFolderCache.removeAllObjects() }
                let result = UIAlertController(
                    title: ok ? "Журнал очищен" : "Ошибка очистки",
                    message: ok
                        ? "SQLite очищена за \(String(format: "%.2f", Double(response["elapsedMs"] as? Int ?? 0) / 1000)) с. Соответствующие локальные снимки и атрибуты Postbox очищаются отдельными пакетами."
                        : "Журнал не изменён или Telegram-аккаунт переключился.",
                    preferredStyle: .alert)
                result.addAction(UIAlertAction(title: "OK", style: .default))
                controller.present(result, animated: true)
            }
        })
        controller.present(alert, animated: true)
    }

    private static func presentClearAllHistory(from controller: UIViewController, account: NSNumber) {
        guard GoldgramArchiveReader.activeAccountId()?.int64Value == account.int64Value else { return }
        let alert = UIAlertController(
            title: "Очистить логи?",
            message: "Удалить всю локальную историю Goldgram текущего аккаунта: сохранённые тексты, редакции и записи об удалениях? Сообщения в Telegram останутся. При включённой записи новые события продолжат сохраняться.",
            preferredStyle: .alert
        )
        alert.addAction(UIAlertAction(title: "Отмена", style: .cancel))
        alert.addAction(UIAlertAction(title: "Очистить", style: .destructive) { [weak controller] _ in
            GoldgramArchiveReader.clearHistory(forAccount: account) { [weak controller] answer in
                guard let controller else { return }
                let status = answer["status"] as? String
                let showResult: (Bool) -> Void = { purged in
                let result = UIAlertController(
                    title: status == "ok" && purged ? "Логи очищены" : "Не удалось полностью очистить логи",
                    message: status == "ok" && purged ? "Локальная история выбранного аккаунта удалена." :
                        status == "account_changed" ? "Аккаунт изменён. Откройте Goldgram в нужном аккаунте и повторите очистку." :
                        "Ошибка локального хранилища. Попробуйте ещё раз.",
                    preferredStyle: .alert
                )
                result.addAction(UIAlertAction(title: "OK", style: .default))
                controller.present(result, animated: true)
                }
                if status == "ok" {
                    GoldgramArchiveScreen.fastFolderCache.removeAllObjects()
                    let retained = answer["retainedItems"] as? [[String: Any]] ?? []
                    purgeRetained(retained, account: account, completion: showResult)
                } else { showResult(false) }
            }
        })
        controller.present(alert, animated: true)
    }

    private func showLocalRecord(_ entry: [String: Any], accountChanged: Bool = false) {
        let controller = UIViewController()
        controller.title = accountChanged ? "Аккаунт изменился" : "Сохранённая запись"
        controller.view.backgroundColor = .systemBackground
        let text = UITextView()
        text.isEditable = false
        text.font = UIFont.systemFont(ofSize: 16)
        text.backgroundColor = .clear
        text.textColor = .label
        text.textContainerInset = UIEdgeInsets(top: 20, left: 16, bottom: 30, right: 16)
        let original = entry["originalText"] as? String
        let latest = entry["latestText"] as? String
        let receiptOnly = original == nil && (latest == nil || latest == "[Содержимое не было получено]")
        let body = [original, latest == original ? nil : latest].compactMap { $0 }.joined(separator: "\n\n")
        text.text = accountChanged ? "Вернись в аккаунт, в котором сохранена эта запись." :
            body + "\n\n" + ((entry["deleted"] as? NSNumber)?.boolValue == true ?
                (receiptOnly ? "Получено только уведомление об удалении. Автор и содержимое этой записи не сохранены." : "Здесь показан сохранённый текст. Копия сообщения для открытия в чате недоступна.") :
                "Сообщение сейчас недоступно в Telegram. Здесь показан сохранённый текст.")
        text.translatesAutoresizingMaskIntoConstraints = false
        controller.view.addSubview(text)
        NSLayoutConstraint.activate([
            text.topAnchor.constraint(equalTo: controller.view.safeAreaLayoutGuide.topAnchor),
            text.bottomAnchor.constraint(equalTo: controller.view.bottomAnchor),
            text.leadingAnchor.constraint(equalTo: controller.view.leadingAnchor),
            text.trailingAnchor.constraint(equalTo: controller.view.trailingAnchor)
        ])
        self.preserveListOnNextAppearance = true
        navigationController?.pushViewController(controller, animated: true)
    }

    private func openMessage(_ entry: [String: Any], accountId: Int64) {
        guard !openingMessage else { return }
        openingMessage = true
        var request: [AnyHashable: Any] = ["action": "prepare_jump", "accountId": NSNumber(value: accountId), "items": [entry]]
        goldgramResolveNativeMetadata(request) { [weak self] response in
            guard let self else { return }
            let status = (response as NSDictionary)["status"] as? String
            guard status == "ok", self.boundAccount == accountId else {
                self.openingMessage = false
                self.showLocalRecord(entry, accountChanged: status == "account_changed"); return
            }
            request["action"] = "open_message"
            if let archiveNavigation = self.navigationController,
               let presenter = archiveNavigation.presentingViewController {
                request["returnNavigation"] = archiveNavigation
                request["returnPresenter"] = presenter
                request["returnSnapshot"] = archiveNavigation.view.snapshotView(afterScreenUpdates: false)
                self.preserveListOnNextAppearance = true
                let open = {
                    goldgramResolveNativeMetadata(request) { [weak self] answer in
                        guard let self else { return }
                        self.openingMessage = false
                        guard (answer as NSDictionary)["status"] as? String != "ok",
                              GoldgramArchiveReader.activeAccountId()?.int64Value == accountId,
                              presenter.viewIfLoaded?.window != nil,
                              presenter.presentedViewController == nil else { return }
                        // A failed native handoff returns the same list as well.
                        presenter.present(archiveNavigation, animated: true) {
                            self.showLocalRecord(entry, accountChanged: false)
                        }
                    }
                }
                presenter.dismiss(animated: true, completion: open)
            } else {
                goldgramResolveNativeMetadata(request) { [weak self] _ in self?.openingMessage = false }
            }
        }
    }

    public override func tableView(_ tableView: UITableView, didSelectRowAt indexPath: IndexPath) {
        tableView.deselectRow(at: indexPath, animated: true)
        if hasMore && indexPath.row == displayItems.count { load(reset: false); return }
        guard displayItems.indices.contains(indexPath.row) else { return }
        let entry = displayItems[indexPath.row]
        if (sources != nil || isLocalSearch), let accountId = boundAccount {
            guard GoldgramArchiveReader.activeAccountId()?.int64Value == accountId else { return }
            openMessage(entry, accountId: accountId)
            return
        }
        guard let members = entry["sources"] as? [[String: Any]], !members.isEmpty else { return }
        let child = GoldgramArchiveScreen(category: category, sources: members,
            displayName: entry["displayName"] as? String)
        child.boundAccount = boundAccount
        self.preserveListOnNextAppearance = true
        navigationController?.pushViewController(child, animated: true)
    }
}


// #255: narrowly scoped existing native resolver for unified search metadata
// and explicit user-initiated exact-message availability check.
@_cdecl("goldgram_unified_metadata_v1")
public func goldgramUnifiedMetadataV1(
    _ raw: UnsafeRawPointer?, _ opaque: UnsafeMutableRawPointer?,
    _ callback: (@convention(c) (UnsafeMutableRawPointer?, UnsafeRawPointer?) -> Void)?
) {
    guard let callback else { return }
    func finish(_ answer: NSDictionary) {
        callback(opaque, UnsafeRawPointer(Unmanaged.passUnretained(answer).toOpaque()))
    }
    guard let raw, Thread.isMainThread else {
        finish(["status": "invalid_request", "items": []]); return
    }
    let request = Unmanaged<NSDictionary>.fromOpaque(raw).takeUnretainedValue()
    guard let account = (request["accountId"] as? NSNumber)?.int64Value,
          GoldgramArchiveReader.activeAccountId()?.int64Value == account,
          let items = request["items"] as? [[String: Any]], items.count <= 30 else {
        finish(["status": "account_changed", "items": []]); return
    }
    // Build the Swift dictionary from validated fields rather than casting
    // NSDictionary across the Objective-C importer. No other actions allowed.
    var nativeRequest: [AnyHashable: Any] = [
        "accountId": NSNumber(value: account), "items": items
    ]
    if let action = request["action"] {
        guard action as? String == "prepare_jump", items.count == 1 else {
            finish(["status": "invalid_request", "items": []]); return
        }
        nativeRequest["action"] = "prepare_jump"
    }
    goldgramResolveNativeMetadata(nativeRequest) { response in
        guard GoldgramArchiveReader.activeAccountId()?.int64Value == account else {
            finish(["status": "account_changed", "items": []]); return
        }
        finish(response as NSDictionary)
    }
}
