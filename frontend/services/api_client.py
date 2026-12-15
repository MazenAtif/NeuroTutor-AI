import requests


class APIError(Exception):
    pass


def api(path, body=None, file=None):
    url = "http://127.0.0.1:8000/api/v1" + path
    try:
        if file is not None:
            result = requests.post(url, files={"file": (file.name, file.getvalue(), "application/pdf")},
                                   timeout=(5, 600))
        elif body is not None:
            result = requests.post(url, json=body, timeout=(5, 600))
        else:
            result = requests.get(url, timeout=(5, 30))
    except requests.Timeout as exc:
        raise APIError("Request timed out. Refresh to check your history.") from exc
    except requests.RequestException as exc:
        raise APIError("Cannot reach NeuroTutor. Check the backend on port 8000.") from exc
    if not result.ok:
        try:
            detail = result.json()["detail"]
        except (ValueError, KeyError):
            detail = "Check the backend terminal and Ollama."
        raise APIError(f"{result.status_code} · {detail}")
    return result.json()
