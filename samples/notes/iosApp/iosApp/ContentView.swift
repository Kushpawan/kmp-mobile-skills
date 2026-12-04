import SwiftUI
import UIKit
import SharedKit

/// Hosts the shared Compose UI (`MainViewController()` in `shared/src/iosMain`).
struct ComposeView: UIViewControllerRepresentable {
    func makeUIViewController(context: Context) -> UIViewController {
        MainViewControllerKt.MainViewController()
    }

    func updateUIViewController(_ uiViewController: UIViewController, context: Context) {}
}

struct ContentView: View {
    var body: some View {
        // Compose's Scaffold applies the safe-area insets itself.
        ComposeView()
            .ignoresSafeArea()
    }
}
