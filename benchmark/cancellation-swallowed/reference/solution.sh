#!/usr/bin/env bash
# Reference fix: rethrow CancellationException before the generic catch.
set -euo pipefail
F=shared/src/commonMain/kotlin/com/example/app/data/remote/SafeApiCall.kt
sed -i.bak 's/^import kotlinx.io.IOException$/import kotlinx.coroutines.CancellationException\
import kotlinx.io.IOException/' $F
sed -i.bak 's/^    } catch (e: ClientRequestException) {$/    } catch (e: CancellationException) {\
        throw e\
    } catch (e: ClientRequestException) {/' $F
rm -f $F.bak
