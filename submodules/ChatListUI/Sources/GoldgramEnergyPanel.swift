import UIKit
import TelegramCore
import Display
#if canImport(Synchronization)
@available(iOS 18.0, *)
private final class GoldgramEnergyLifecycle: NSObject {
    static let shared = GoldgramEnergyLifecycle()
    private var observing = false
    static var thermal: Int { ProcessInfo.processInfo.thermalState.rawValue }
    func install() {
        guard !observing else { return }
        observing = true
        let center = NotificationCenter.default
        center.addObserver(self, selector: #selector(pause(_:)), name: UIApplication.willResignActiveNotification, object: nil)
        center.addObserver(self, selector: #selector(resume(_:)), name: UIApplication.didBecomeActiveNotification, object: nil)
        center.addObserver(self, selector: #selector(thermalChanged(_:)), name: ProcessInfo.thermalStateDidChangeNotification, object: nil)
    }
    func remove() {
        guard observing else { return }
        observing = false
        NotificationCenter.default.removeObserver(self)
    }
    @objc private func pause(_ notification: Notification) { GoldgramEnergyMonitor.pause() }
    @objc private func resume(_ notification: Notification) { GoldgramEnergyMonitor.resume(thermal: Self.thermal) }
    @objc private func thermalChanged(_ notification: Notification) {
        if Thread.isMainThread { recordThermal() }
        else { DispatchQueue.main.async { [weak self] in self?.recordThermal() } }
    }
    private func recordThermal() {
        guard observing else { return }
        GoldgramEnergyMonitor.thermalChanged(Self.thermal)
    }
}

@available(iOS 18.0, *)
final class GoldgramEnergyPanel: UITableViewController {
    private let session = GoldgramEnergyMonitor.self
    private var scenario: GoldgramEnergyMonitor.Scenario = .list
    private var mode: GoldgramEnergyMonitor.Mode = .counters
    private static var sharing = false
    private let scenarios = ["Список чатов", "Канал", "Комментарии", "Текст", "Медиа", "Поиск", "Фон / возврат"]
    private let modes = ["Контроль (без счётчиков)", "Счётчики", "Выборка 1/64"]
    init() { super.init(style: .insetGrouped) }
    required init?(coder: NSCoder) { fatalError("init(coder:) has not been implemented") }
    override func viewDidLoad() { super.viewDidLoad(); title = "Energy Monitor" }
    override func viewWillAppear(_ animated: Bool) { super.viewWillAppear(animated); tableView.reloadData() }
    override func viewDidAppear(_ animated: Bool) {
        super.viewDidAppear(animated)
        GoldgramEnergyMonitor.panelAppeared(self)
    }
    override func viewWillDisappear(_ animated: Bool) {
        super.viewWillDisappear(animated)
        GoldgramEnergyMonitor.panelDisappeared(self)
    }
    private var configurable: Bool { session.state == .idle || session.state == .ready }
    private var measuring: Bool { session.state == .running || session.state == .paused }
    override func numberOfSections(in tableView: UITableView) -> Int { 2 }
    override func tableView(_ tableView: UITableView, numberOfRowsInSection section: Int) -> Int { section == 0 ? 3 : 5 }
    override func tableView(_ tableView: UITableView, titleForHeaderInSection section: Int) -> String? {
        if section == 0 { return "Энергопотребление и диагностика" }
        switch session.state {
        case .idle: return "Выключено"
        case .running: return "Измерение идёт"
        case .paused: return "Пауза"
        case .collecting: return "Получение сводки"
        case .ready: return session.summary != nil ? "Сводка готова" : "Сводка недоступна"
        }
    }
    override func tableView(_ tableView: UITableView, titleForFooterInSection section: Int) -> String? {
        if section == 1 && session.state == .ready && session.summary == nil {
            return "Не удалось сформировать JSON в пределах лимита 256 КиБ. Начните новый короткий замер. Неполный файл не экспортируется."
        }
        return section == 0 ? "60 Гц: ограничение собственных анимаций и списков iPhone. Выключено — адаптивная частота до возможностей дисплея. iOS управляет физической частотой экрана. Во время замера переключатель заблокирован. CPU-время не равно джоулям." : "Нет автоматического экспорта. При серьёзном нагреве остановите тест. Сводка хранится в памяти до удаления или нового запуска."
    }
    override func tableView(_ tableView: UITableView, cellForRowAt indexPath: IndexPath) -> UITableViewCell {
        let cell = UITableViewCell(style: .value1, reuseIdentifier: nil)
        var enabled = true
        if indexPath.section == 0 && indexPath.row == 2 {
            cell.textLabel?.text = "Ограничение до 60 Гц"
            cell.textLabel?.numberOfLines = 0
            let control = UISwitch()
            control.isOn = GoldgramRefreshRatePolicy.isLimited
            control.isEnabled = configurable && UIDevice.current.userInterfaceIdiom == .phone
            control.accessibilityLabel = "Ограничение до 60 Гц"
            control.addTarget(self, action: #selector(refreshRateChanged(_:)), for: .valueChanged)
            cell.accessoryView = control
            cell.selectionStyle = .none
            return cell
        } else if indexPath.section == 0 {
            cell.textLabel?.text = indexPath.row == 0 ? "Сценарий" : "Режим"
            cell.detailTextLabel?.text = indexPath.row == 0 ? scenarios[scenario.rawValue] : modes[mode.rawValue]
            enabled = configurable
        } else {
            cell.textLabel?.text = ["Начать", "Остановить", "Показать сводку", "Экспортировать JSON", "Удалить измерения"][indexPath.row]
            switch indexPath.row {
            case 0: enabled = configurable && !Self.sharing
            case 1: enabled = measuring || session.state == .collecting
                if session.state == .collecting { cell.textLabel?.text = "Завершить частично" }
            case 2: enabled = session.summary != nil
            case 3: enabled = session.summary != nil && !Self.sharing
            default: enabled = session.state != .idle && !Self.sharing
            }
        }
        cell.textLabel?.textColor = enabled ? .label : .secondaryLabel
        cell.selectionStyle = enabled ? .default : .none
        return cell
    }
    override func tableView(_ tableView: UITableView, didSelectRowAt indexPath: IndexPath) {
        tableView.deselectRow(at: indexPath, animated: true)
        if indexPath.section == 0 {
            guard configurable, indexPath.row < 2 else { return }
            let chooseScenario = indexPath.row == 0
            let sheet = UIAlertController(title: chooseScenario ? "Сценарий" : "Режим", message: nil, preferredStyle: .actionSheet)
            for (index, name) in (chooseScenario ? scenarios : modes).enumerated() {
                sheet.addAction(UIAlertAction(title: name, style: .default) { [weak self] _ in
                    guard let self, self.configurable else { return }
                    if chooseScenario { self.scenario = GoldgramEnergyMonitor.Scenario(rawValue: index) ?? .list }
                    else { self.mode = GoldgramEnergyMonitor.Mode(rawValue: index) ?? .counters }
                    self.tableView.reloadData()
                })
            }
            sheet.addAction(UIAlertAction(title: "Отмена", style: .cancel))
            sheet.popoverPresentationController?.sourceView = tableView
            sheet.popoverPresentationController?.sourceRect = tableView.rectForRow(at: indexPath)
            present(sheet, animated: true); return
        }
        switch indexPath.row {
        case 0:
            guard configurable, !Self.sharing, UIApplication.shared.applicationState == .active else { return }
            guard session.begin(scenario: scenario, mode: mode, thermal: GoldgramEnergyLifecycle.thermal) else { notice("Не удалось начать. Повторите вручную."); return }
            GoldgramEnergyMonitor.panelAppeared(self)
            GoldgramEnergyLifecycle.shared.install()
        case 1:
            if session.state == .collecting {
                _ = session.finishPartial(); tableView.reloadData(); return
            }
            guard measuring else { return }
            guard session.stop(completion: { [weak self] in self?.tableView.reloadData() }) else { notice("Не удалось остановить. Повторите вручную."); return }
            GoldgramEnergyLifecycle.shared.remove()
        case 2:
            guard let data = session.summary, let text = String(data: data, encoding: .utf8) else { return }
            let page = UIViewController(); page.title = "Сводка"
            let view = UITextView(); view.isEditable = false; view.font = .monospacedSystemFont(ofSize: 13, weight: .regular)
            view.text = text; page.view = view; navigationController?.pushViewController(page, animated: true)
        case 3:
            guard !Self.sharing, let data = session.summary else { return }
            guard let url = GoldgramEnergyMonitor.export(data) else { notice("Защищённый экспорт недоступен."); return }
            Self.sharing = true
            let share = UIActivityViewController(activityItems: [url], applicationActivities: nil)
            share.popoverPresentationController?.sourceView = tableView
            share.popoverPresentationController?.sourceRect = tableView.rectForRow(at: indexPath)
            share.completionWithItemsHandler = { [weak self] _, _, _, _ in
                DispatchQueue.main.async {
                    GoldgramEnergyMonitor.clearExport(); Self.sharing = false; self?.tableView.reloadData()
                }
            }
            present(share, animated: true)
        default:
            guard !Self.sharing else { return }
            guard session.discard() else { notice("Не удалось удалить. Повторите вручную."); return }
            GoldgramEnergyLifecycle.shared.remove(); GoldgramEnergyMonitor.clearExport()
        }
        tableView.reloadData()
    }
    @objc private func refreshRateChanged(_ sender: UISwitch) {
        guard configurable, UIDevice.current.userInterfaceIdiom == .phone else {
            sender.isOn = GoldgramRefreshRatePolicy.isLimited
            return
        }
        GoldgramRefreshRatePolicy.setLimited(sender.isOn)
    }
    private func notice(_ message: String) {
        let alert = UIAlertController(title: "Energy Monitor", message: message, preferredStyle: .alert)
        alert.addAction(UIAlertAction(title: "OK", style: .default)); present(alert, animated: true)
    }
}
#endif
