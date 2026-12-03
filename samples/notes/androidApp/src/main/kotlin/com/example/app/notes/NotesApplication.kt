package com.example.app.notes

import android.app.Application
import com.example.app.di.initKoin
import org.koin.android.ext.koin.androidContext

class NotesApplication : Application() {
    override fun onCreate() {
        super.onCreate()
        initKoin { androidContext(this@NotesApplication) }
    }
}
