// Minimal SwiftUI front end. NOT compiled.
import SwiftUI

@main
struct QCYAnalyzerApp: App {
    @StateObject private var monitor = BLEMonitor()
    var body: some Scene { WindowGroup { ContentView().environmentObject(monitor) } }
}

struct ContentView: View {
    @EnvironmentObject var monitor: BLEMonitor
    @State private var pendingHex = ""
    @State private var confirm = false

    var body: some View {
        NavigationStack {
            List {
                Section("Durum") { Text(monitor.status) }
                Section("Paketler") {
                    ForEach(monitor.packets.reversed()) { p in
                        VStack(alignment: .leading) {
                            Text("\(p.direction.uppercased()) \(p.characteristic)  \(p.timestamp.formatted(date: .omitted, time: .standard))").font(.caption)
                            Text(p.rawHex).font(.system(.footnote, design: .monospaced))
                            Text(p.interpretation).font(.caption2).foregroundStyle(.secondary)
                        }
                    }
                }
                Section("Onaylı okuma (yalnızca belgelenmiş okuma komutları)") {
                    TextField("HEX", text: $pendingHex).font(.system(.body, design: .monospaced))
                    Button("Gönder…") { confirm = true }.disabled(pendingHex.isEmpty)
                }
            }
            .navigationTitle("QCY E20 Analyzer")
            .toolbar {
                Button("Tara") { monitor.scan() }
                ShareLink(item: String(decoding: monitor.exportJSON() ?? Data(), as: UTF8.self)) { Text("JSON") }
            }
            .alert("Bu HEX gönderilsin mi?", isPresented: $confirm) {
                Button("Gönder", role: .destructive) { monitor.status = monitor.sendApprovedRead(pendingHex) }
                Button("Vazgeç", role: .cancel) {}
            } message: { Text(pendingHex) }
        }
    }
}
