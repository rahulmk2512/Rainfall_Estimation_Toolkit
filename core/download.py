from core import mdapi


def prepare_download(
    username,
    password,
    start,
    end,
    source,
    log,
):
    dataset_map = {
        "TERLS": "RCTLS_L2B_STD",
        "SHAR": "RSHAR_L2B_STD",
        "CHERRAPUNJI": "RSCHR_L2B_STD",
    }

    dataset_id = dataset_map.get(source)
    if not dataset_id:
        log(f"❌ Unknown source: {source}")
        return None

    tokens = mdapi.get_token(username, password, log)

    if not tokens or not tokens.get("access_token"):
        return None

    total, entries, size_mb = mdapi.search_results(dataset_id, start, end, log)

    if total == 0:
        log("⚠ No files found")
        return None

    return {
        "entries": entries,
        "access_token": tokens["access_token"],
        "total_files": total,
        "total_size_mb": size_mb,
        "estimated_total_bytes": max(int(size_mb * 1024 * 1024), 0),
        "source": source,
        "start": start,
        "end": end,
    }


def run_download_plan(
    plan,
    output,
    log,
    file_started=None,
    file_progress=None,
    total_progress=None,
    is_running=None,
):
    success, _count = mdapi.fetch_and_download_data(
        plan["entries"],
        plan["access_token"],
        output,
        log,
        total_size_bytes=plan.get("estimated_total_bytes", 0),
        file_started=file_started,
        file_progress=file_progress,
        total_progress=total_progress,
        is_running=is_running,
    )
    return success


def run_download(
    username,
    password,
    start,
    end,
    source,
    output,
    log,
    file_started=None,
    file_progress=None,
    total_progress=None,
    is_running=None,
):
    plan = prepare_download(username, password, start, end, source, log)
    if not plan:
        return False

    return run_download_plan(
        plan,
        output,
        log,
        file_started=file_started,
        file_progress=file_progress,
        total_progress=total_progress,
        is_running=is_running,
    )
