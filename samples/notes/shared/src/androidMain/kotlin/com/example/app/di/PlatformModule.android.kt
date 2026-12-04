package com.example.app.di

import com.example.app.data.local.databaseBuilder
import org.koin.android.ext.koin.androidContext
import org.koin.core.module.Module
import org.koin.dsl.module

actual val platformModule: Module = module {
    single { databaseBuilder(androidContext()) }
}
