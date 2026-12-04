#!/usr/bin/env bash
# Broken starting point: safeApiCall catches Exception and so swallows CancellationException.
set -euo pipefail
D=shared/src/commonMain/kotlin/com/example/app
mkdir -p $D/data/remote $D/ui/notes
cat > $D/data/remote/SafeApiCall.kt <<'KT'
package com.example.app.data.remote

import io.ktor.client.plugins.ClientRequestException
import io.ktor.client.plugins.ServerResponseException
import kotlinx.io.IOException

sealed interface ApiResult<out T> {
    data class Success<T>(val data: T) : ApiResult<T>
    data class Error(val error: DataError) : ApiResult<Nothing>
}

enum class DataError { NETWORK, CLIENT, SERVER, UNKNOWN }

suspend fun <T> safeApiCall(block: suspend () -> T): ApiResult<T> =
    try {
        ApiResult.Success(block())
    } catch (e: ClientRequestException) {
        ApiResult.Error(DataError.CLIENT)
    } catch (e: ServerResponseException) {
        ApiResult.Error(DataError.SERVER)
    } catch (e: IOException) {
        ApiResult.Error(DataError.NETWORK)
    } catch (e: Exception) {
        ApiResult.Error(DataError.UNKNOWN)
    }
KT
cat > $D/data/remote/NotesApi.kt <<'KT'
package com.example.app.data.remote

import io.ktor.client.HttpClient
import io.ktor.client.call.body
import io.ktor.client.request.get

class NotesApi(private val client: HttpClient) {
    suspend fun getNotes(): List<NoteDto> = client.get("notes").body()
}

@kotlinx.serialization.Serializable
data class NoteDto(val id: String, val title: String)
KT
cat > $D/ui/notes/NotesViewModel.kt <<'KT'
package com.example.app.ui.notes

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.example.app.data.remote.ApiResult
import com.example.app.data.remote.NotesApi
import com.example.app.data.remote.safeApiCall
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch

data class NotesUiState(val titles: List<String> = emptyList(), val error: Boolean = false)

class NotesViewModel(private val api: NotesApi) : ViewModel() {
    private val _state = MutableStateFlow(NotesUiState())
    val state: StateFlow<NotesUiState> = _state

    fun load() {
        viewModelScope.launch {
            when (val result = safeApiCall { api.getNotes() }) {
                is ApiResult.Success -> _state.update { it.copy(titles = result.data.map { n -> n.title }) }
                is ApiResult.Error -> _state.update { it.copy(error = true) }
            }
        }
    }
}
KT
