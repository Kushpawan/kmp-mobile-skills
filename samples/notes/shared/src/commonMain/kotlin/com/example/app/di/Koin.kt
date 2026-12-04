package com.example.app.di

import com.example.app.data.NoteRepository
import com.example.app.data.RoomNoteRepository
import com.example.app.data.local.AppDatabase
import com.example.app.data.local.createAppDatabase
import com.example.app.ui.editor.NoteEditorViewModel
import com.example.app.ui.list.NotesListViewModel
import org.koin.core.context.startKoin
import org.koin.core.module.Module
import org.koin.core.module.dsl.viewModel
import org.koin.dsl.KoinAppDeclaration
import org.koin.dsl.module
import org.koin.mp.KoinPlatform

/** Provides `RoomDatabase.Builder<AppDatabase>` for the current platform. */
expect val platformModule: Module

val appModule = module {
    single<AppDatabase> { createAppDatabase(get()) }
    single { get<AppDatabase>().noteDao() }
    single<NoteRepository> { RoomNoteRepository(get()) }
    viewModel { NotesListViewModel(get()) }
    viewModel { (noteId: Long) -> NoteEditorViewModel(noteId, get()) }
}

/** Starts Koin once per process; later calls are ignored. */
fun initKoin(config: KoinAppDeclaration = {}) {
    if (KoinPlatform.getKoinOrNull() != null) return
    startKoin {
        config()
        modules(platformModule, appModule)
    }
}
