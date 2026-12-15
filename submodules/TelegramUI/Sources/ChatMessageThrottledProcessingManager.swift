import Foundation
import UIKit
import SwiftSignalKit
import TelegramCore

final class ChatMessageThrottledProcessingManager {
    private let queue = Queue.mainQueue()
    
    private let delay: Double
    private let submitInterval: Double?
    
    var process: ((Set<EngineMessageAndThreadId>) -> Void)?
    
    private var timer: SwiftSignalKit.Timer?
    private var processedList: [EngineMessageAndThreadId] = []
    private var processed: [EngineMessageAndThreadId: Double] = [:]
    private var buffer = Set<EngineMessageAndThreadId>()
    
    init(delay: Double = 1.0, submitInterval: Double? = nil) {
        self.delay = delay
        self.submitInterval = submitInterval
    }
    
    func setProcess(process: @escaping (Set<EngineMessageAndThreadId>) -> Void) {
        self.queue.async {
            self.process = process
        }
    }
    
    func add(_ messageIds: [EngineMessageAndThreadId]) {
        self.queue.async { [weak self] in
            guard let self else {
                return
            }

            let timestamp = CFAbsoluteTimeGetCurrent()
            
            for id in messageIds {
                if let processedTimestamp = self.processed[id] {
                    if let submitInterval = self.submitInterval, (submitInterval.isZero || (timestamp - processedTimestamp) >= submitInterval) {
                        self.processed[id] = timestamp
                        self.processedList.append(id)
                        self.buffer.insert(id)
                    }
                } else {
                    self.processed[id] = timestamp
                    self.processedList.append(id)
                    self.buffer.insert(id)
                }
            }
            
            if self.processedList.count > 1000 {
                for i in 0 ..< 200 {
                    self.processed.removeValue(forKey: self.processedList[i])
                }
                self.processedList.removeSubrange(0 ..< 200)
            }
            
            // A suppressed duplicate must not schedule an empty batch.
            if self.timer == nil && !self.buffer.isEmpty {
                var completionImpl: (() -> Void)?
                let timer = SwiftSignalKit.Timer(timeout: self.delay, repeat: false, completion: {
                    completionImpl?()
                }, queue: self.queue)
                completionImpl = { [weak self, weak timer] in
                    if let strongSelf = self {
                        guard let timer = timer, strongSelf.timer === timer else { return }
                        strongSelf.timer = nil
                        let buffer = strongSelf.buffer
                        strongSelf.buffer.removeAll()
                        if !buffer.isEmpty {
                            strongSelf.process?(buffer)
                        }
                    }
                }
                self.timer = timer
                timer.start()
            }
        }
    }
}


final class ChatMessageVisibleThrottledProcessingManager {
    private let queue = Queue.mainQueue()
    
    private let interval: Double
    
    private var currentIds = Set<EngineMessageAndThreadId>()
    private var suspended = false
    
    var process: ((Set<EngineMessageAndThreadId>) -> Void)?
    
    private var timer: SwiftSignalKit.Timer?

    init(interval: Double = 5.0) {
        self.interval = interval
    }

    // The existing immediate update is kept; only a nonempty set needs a
    // periodic refresh. Keep the cadence while the set remains nonempty.
    private func startTimerIfNeeded() {
        guard !self.suspended, self.timer == nil, !self.currentIds.isEmpty else { return }
        let timer = SwiftSignalKit.Timer(timeout: self.interval, repeat: true, completion: { [weak self] (timer: SwiftSignalKit.Timer) in
            guard let self, !self.suspended, self.timer === timer, !self.currentIds.isEmpty else { return }
            self.process?(self.currentIds)
        }, queue: self.queue)
        self.timer = timer
        timer.start()
    }

    deinit {
        self.timer?.invalidate()
    }

    func setProcess(process: @escaping (Set<EngineMessageAndThreadId>) -> Void) {
        self.queue.async {
            self.process = process
        }
    }

    // The owner's visibility changes admission, not the latest candidate set.
    // No new timer or RPC while suspended; resume once with the latest set.
    func setSuspended(_ suspended: Bool) {
        self.queue.async {
            guard self.suspended != suspended else { return }
            self.suspended = suspended
            if suspended {
                self.timer?.invalidate()
                self.timer = nil
            } else if !self.currentIds.isEmpty {
                self.startTimerIfNeeded()
                self.process?(self.currentIds)
            }
        }
    }

    func update(_ ids: Set<EngineMessageAndThreadId>) {
        self.queue.async {
            if self.currentIds != ids {
                self.currentIds = ids
                if ids.isEmpty {
                    self.timer?.invalidate()
                    self.timer = nil
                } else if !self.suspended {
                    self.startTimerIfNeeded()
                    self.process?(self.currentIds)
                }
            }
        }
    }
}
