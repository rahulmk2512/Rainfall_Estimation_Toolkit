import os
import time

import requests

# ---------------- API URLs ----------------
token_url = "https://mosdac.gov.in/download_api/gettoken"
search_url = "https://mosdac.gov.in/apios/datasets.json"
download_url = "https://mosdac.gov.in/download_api/download"
REQUEST_TIMEOUT = 30
FULL_DOWNLOAD_RESTARTS = 2
METADATA_REQUEST_RETRIES = 2


def _request_with_retries(method, url, log, action_label, **kwargs):
    total_attempts = METADATA_REQUEST_RETRIES + 1
    last_error = None

    for attempt in range(total_attempts):
        try:
            if attempt > 0:
                log(f"🔁 Retrying {action_label.lower()} ({attempt + 1}/{total_attempts})")
                time.sleep(min(attempt, 2))
            return method(url, **kwargs)
        except requests.exceptions.Timeout as exc:
            last_error = exc
            log(
                f"⚠ {action_label} timed out "
                f"({attempt + 1}/{total_attempts}): {exc}"
            )
        except requests.exceptions.RequestException as exc:
            last_error = exc
            log(
                f"⚠ {action_label} request failed "
                f"({attempt + 1}/{total_attempts}): {exc}"
            )

    raise last_error

# ---------------- LOGIN ----------------
def get_token(username, password, log):

    log("🔐 Logging in...")

    data = {
        "username": username,
        "password": password
    }

    try:
        response = _request_with_retries(
            requests.post,
            token_url,
            log,
            "Login",
            json=data,
            timeout=REQUEST_TIMEOUT,
        )

        if response.status_code != 200:
            log(f"❌ Login failed: {response.text}")
            return None

        token_response = response.json()

        log("✅ Login successful")

        return {
            "access_token": token_response.get("access_token"),
            "refresh_token": token_response.get("refresh_token")
        }

    except Exception as e:
        log(f"❌ Login error: {e}")
        return None


# ---------------- SEARCH ----------------
def search_results(datasetId, start, end, log):

    log("🔍 Searching data...")

    params = {
        "datasetId": datasetId,
        "startTime": start,
        "endTime": end
    }

    try:
        res = _request_with_retries(
            requests.get,
            search_url,
            log,
            "Search",
            params=params,
            timeout=REQUEST_TIMEOUT,
        )
        log(f"requests.get: {res}")
        if res.status_code != 200:
            log(f"❌ Search failed: {res.text}")
            return 0, [], 0

        data = res.json()

        total = data.get("totalResults", 0)
        size = float(data.get("totalSizeMB", 0) or 0)
        entries = data.get("entries", [])

        log(f"📦 Found {total} files | Size: {size:.2f} MB")

        return total, entries, size

    except Exception as e:
        log(f"❌ Search error: {e}")
        return 0, [], 0


# ---------------- DOWNLOAD ----------------
def _remove_partial_file(file_path):
    if os.path.exists(file_path):
        os.remove(file_path)


def _entry_filename(item, index):
    return item.get("identifier") or f"record_{index}"


def _download_file_once(access_token, record_id, filename, output, log, progress=None, is_running=None):
    headers = {"Authorization": f"Bearer {access_token}"}
    params = {"id": record_id}
    file_path = os.path.join(output, filename)

    try:
        response = requests.get(
            download_url,
            headers=headers,
            params=params,
            stream=True,
            timeout=REQUEST_TIMEOUT,
        )

        if response.status_code != 200:
            log(f"❌ Failed: {filename}")
            return False, 0, 0, "error"

        total_bytes = int(response.headers.get("Content-Length", 0) or 0)
        downloaded_bytes = 0

        if progress is not None:
            progress(0, total_bytes)

        with open(file_path, "wb") as f:
            for chunk in response.iter_content(chunk_size=8192):
                if is_running is not None and not is_running():
                    raise InterruptedError("Download aborted")
                if chunk:
                    f.write(chunk)
                    downloaded_bytes += len(chunk)
                    if progress is not None:
                        progress(downloaded_bytes, total_bytes)

        actual_bytes = os.path.getsize(file_path) if os.path.exists(file_path) else 0
        if total_bytes > 0 and actual_bytes != total_bytes:
            log(
                f"⚠ Incomplete download detected for {filename}: "
                f"{actual_bytes}/{total_bytes} bytes"
            )
            _remove_partial_file(file_path)
            return False, actual_bytes, total_bytes, "partial"

        log(f"⬇ Downloaded: {filename}")
        return True, downloaded_bytes, total_bytes, None

    except InterruptedError:
        _remove_partial_file(file_path)
        return False, 0, 0, "aborted"

    except Exception as e:
        _remove_partial_file(file_path)
        log(f"❌ Download error {filename}: {e}")
        return False, 0, 0, "error"


def download_file(access_token, record_id, filename, output, log, progress=None, is_running=None):
    ok, downloaded_bytes, _total_bytes, status = _download_file_once(
        access_token,
        record_id,
        filename,
        output,
        log,
        progress=progress,
        is_running=is_running,
    )
    return ok, downloaded_bytes, status == "partial"


# ---------------- FETCH + DOWNLOAD ----------------
def fetch_and_download_data(
    entries,
    access_token,
    output,
    log,
    total_size_bytes=0,
    file_started=None,
    file_progress=None,
    total_progress=None,
    is_running=None,
):

    os.makedirs(output, exist_ok=True)

    total_entries = len(entries)
    incomplete_files = []

    total_passes = FULL_DOWNLOAD_RESTARTS + 1
    for pass_index in range(total_passes):
        if is_running is not None and not is_running():
            log("⏹ Download stopped before completion")
            return False, 0

        pass_number = pass_index + 1
        if pass_index == 0:
            log(f"📁 Starting full download pass {pass_number}/{total_passes}")
        else:
            log(f"🔁 Restarting full download pass {pass_number}/{total_passes}")

        downloaded_total = 0
        incomplete_files = []

        for i, item in enumerate(entries, start=1):
            if is_running is not None and not is_running():
                log("⏹ Download stopped before completion")
                return False, 0

            filename = _entry_filename(item, i)
            file_path = os.path.join(output, filename)
            record_id = item.get("id")

            if file_started is not None:
                file_started(filename, i, total_entries)

            if os.path.isfile(file_path):
                existing_bytes = os.path.getsize(file_path)
                downloaded_total += existing_bytes
                log(f"⏭ [{i}/{total_entries}] Skipping existing file: {filename}")
                if file_progress is not None:
                    file_progress(existing_bytes, existing_bytes)
                if total_progress is not None:
                    total_progress(downloaded_total, total_size_bytes or 0)
                continue

            if record_id is None:
                log(f"⚠ Missing record id, cannot download: {filename}")
                incomplete_files.append(filename)
                if file_progress is not None:
                    file_progress(0, 0)
                if total_progress is not None:
                    total_progress(downloaded_total, total_size_bytes or 0)
                continue

            log(f"⬇ [{i}/{total_entries}] {filename}")

            def on_file_progress(downloaded_bytes, file_total_bytes):
                if file_progress is not None:
                    file_progress(downloaded_bytes, file_total_bytes)
                if total_progress is not None:
                    total_progress(downloaded_total + downloaded_bytes, total_size_bytes or 0)

            ok, bytes_downloaded, was_partial = download_file(
                access_token,
                record_id,
                filename,
                output,
                log,
                progress=on_file_progress,
                is_running=is_running,
            )

            if ok:
                downloaded_total += bytes_downloaded
            else:
                if was_partial:
                    log(f"🗑 Deleted partial file: {filename}")
                incomplete_files.append(filename)

            if total_progress is not None:
                total_progress(downloaded_total, total_size_bytes or 0)

        if not incomplete_files:
            break

        if pass_index < total_passes - 1:
            log(
                f"🔄 Pass {pass_number}/{total_passes} finished with "
                f"{len(incomplete_files)} incomplete file(s). Restarting full scan..."
            )

    complete_files = 0
    for i, item in enumerate(entries, start=1):
        filename = _entry_filename(item, i)
        if os.path.isfile(os.path.join(output, filename)):
            complete_files += 1

    if incomplete_files:
        log("⚠ Partially downloaded or missing files after all passes:")
        for filename in incomplete_files:
            log(f" - {filename}")

    log(f"✅ Download complete: {complete_files}/{total_entries}")

    return complete_files == total_entries, complete_files
