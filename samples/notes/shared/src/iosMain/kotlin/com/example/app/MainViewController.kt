package com.example.app

import androidx.compose.ui.window.ComposeUIViewController
import com.example.app.di.initKoin
import com.example.app.ui.App
import platform.UIKit.UIViewController

/** Entry point for the SwiftUI host (`MainViewControllerKt.MainViewController()`). */
@Suppress("FunctionName", "unused")
fun MainViewController(): UIViewController {
    initKoin()
    return ComposeUIViewController { App() }
}
