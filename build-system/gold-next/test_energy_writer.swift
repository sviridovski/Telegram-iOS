import Foundation

@main struct WriterFixture {
    static func main() {
        if #available(macOS 15.0, iOS 18.0, *) { run() }
    }
    @available(macOS 15.0, iOS 18.0, *) static func run() {
        let q = DispatchQueue(label: "fixture.writer")
        let p = GoldgramEnergyWriterProbe(queue: q)
        q.sync { p.record(.commitOK, units: 999) }
        precondition(p.configure(1, active: true))
        p.record(.commitOK, units: 999) // wrong queue
        q.sync { p.record(.event0Attempt, units: 4); p.record(.commitOK); p.record(.committed0); p.record(.busy) }
        precondition(p.configure(1, active: false))
        q.sync { p.record(.commitOK, units: 999) }
        precondition(p.configure(1, active: true))
        q.sync { p.record(.commitOK); p.record(.committed0); p.record(.groupItems, units: 3); p.record(.knownAttempt, units: .max); p.record(.knownAttempt) }
        precondition(p.configure(1, active: false))
        let done = DispatchSemaphore(value: 0)
        p.snapshot(1) { values, overflow in
            let a = values!
            precondition(a.count == 32 && overflow)
            precondition(a[GoldgramEnergyWriterProbe.Metric.commitOK.rawValue] == 2)
            precondition(a[GoldgramEnergyWriterProbe.Metric.event0Attempt.rawValue] == 4)
            precondition(a[GoldgramEnergyWriterProbe.Metric.committed0.rawValue] == 2)
            precondition(a[GoldgramEnergyWriterProbe.Metric.knownAttempt.rawValue] == .max)
            precondition(a[GoldgramEnergyWriterProbe.Metric.groupItems.rawValue] == 3)
            done.signal()
        }
        precondition(done.wait(timeout: .now()+2) == .success)
        precondition(p.configure(2, active: true)); precondition(p.configure(2, active: false))
        p.snapshot(2) { values, overflow in precondition(values?.allSatisfy{$0 == 0} == true && !overflow); done.signal() }
        precondition(done.wait(timeout: .now()+2) == .success)
        precondition(p.configure(3, active: true)); precondition(p.configure(3, active: false))
        precondition(p.configure(4, active: true))
        p.snapshot(3) { values, _ in precondition(values == nil); done.signal() }
        precondition(done.wait(timeout: .now()+2) == .success)
        q.sync { p.record(.rollbackOK) }
        precondition(p.configure(4, active: false))
        p.snapshot(4) { values, _ in precondition(values?[GoldgramEnergyWriterProbe.Metric.rollbackOK.rawValue] == 1); done.signal() }
        precondition(done.wait(timeout: .now()+2) == .success)
        precondition(!p.configure(0, active: true) && !p.configure(.max, active: true))
        let otherQueue = DispatchQueue(label: "fixture.other")
        let other = GoldgramEnergyWriterProbe(queue: otherQueue)
        for g in 5...104 {
            let generation = UInt64(g)
            precondition(p.configure(generation, active: true))
            otherQueue.sync { other.record(.commitOK, units: 999) }
            q.sync { p.record(.commitOK) }
            precondition(p.configure(generation, active: false))
            p.snapshot(generation) { values, _ in precondition(values?[2] == 1); done.signal() }
            precondition(done.wait(timeout: .now()+2) == .success)
        }
        precondition(other.configure(105, active: true)); precondition(other.configure(105, active: false))
        other.snapshot(105) { values, overflow in precondition(values?.allSatisfy{$0 == 0} == true && !overflow); done.signal() }
        precondition(done.wait(timeout: .now()+2) == .success)
        print("EN-04 writer fixture PASS: off/wrong queue/pause, exact units, saturation, zero observed, stale generation")
    }
}
