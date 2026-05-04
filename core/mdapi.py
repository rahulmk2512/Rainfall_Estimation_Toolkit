import os

import requests

# ---------------- API URLs ----------------
token_url = "https://mosdac.gov.in/download_api/gettoken"
search_url = "https://mosdac.gov.in/apios/datasets.json"
download_url = "https://mosdac.gov.in/download_api/download"
REQUEST_TIMEOUT = 30

# ---------------- LOGIN ----------------
def get_token(username, password, log):

    log("🔐 Logging in...")

    data = {
        "username": username,
        "password": password
    }

    try:
        response = requests.post(token_url, json=data, timeout=REQUEST_TIMEOUT)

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
        res = requests.get(search_url, params=params, timeout=REQUEST_TIMEOUT)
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
def download_file(access_token, record_id, filename, output, log, progress=None, is_running=None):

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
            return False, 0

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

        log(f"⬇ Downloaded: {filename}")
        return True, downloaded_bytes

    except InterruptedError:
        if os.path.exists(file_path):
            os.remove(file_path)
        return False, 0

    except Exception as e:
        if os.path.exists(file_path):
            os.remove(file_path)
        log(f"❌ Download error {filename}: {e}")
        return False, 0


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

    success_count = 0
    total_entries = len(entries)
    downloaded_total = 0

    for i, item in enumerate(entries, start=1):

        if is_running is not None and not is_running():
            log("⏹ Download stopped before completion")
            return False, success_count

        filename = item.get("identifier") or f"record_{i}"
        record_id = item.get("id")

        if record_id is None:
            log(f"⚠ Skipping entry without id: {filename}")
            if file_started is not None:
                file_started(filename, i, total_entries)
            if file_progress is not None:
                file_progress(0, 0)
            continue

        log(f"⬇ [{i}/{total_entries}] {filename}")

        if file_started is not None:
            file_started(filename, i, total_entries)

        def on_file_progress(downloaded_bytes, file_total_bytes):
            if file_progress is not None:
                file_progress(downloaded_bytes, file_total_bytes)
            if total_progress is not None:
                estimated_total = total_size_bytes or 0
                total_progress(downloaded_total + downloaded_bytes, estimated_total)

        ok, bytes_downloaded = download_file(
            access_token,
            record_id,
            filename,
            output,
            log,
            progress=on_file_progress,
            is_running=is_running,
        )

        if ok:
            success_count += 1
            downloaded_total += bytes_downloaded

        if total_progress is not None:
            total_progress(downloaded_total, total_size_bytes or 0)

    log(f"✅ Download complete: {success_count}/{total_entries}")

    return success_count == total_entries, success_count
