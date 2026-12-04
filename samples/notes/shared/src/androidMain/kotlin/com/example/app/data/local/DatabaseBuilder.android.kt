package com.example.app.data.local

import android.content.Context
import androidx.room3.Room
import androidx.room3.RoomDatabase

fun databaseBuilder(context: Context): RoomDatabase.Builder<AppDatabase> {
    val appContext = context.applicationContext
    return Room.databaseBuilder<AppDatabase>(
        appContext,
        appContext.getDatabasePath(DATABASE_NAME).absolutePath,
    )
}
