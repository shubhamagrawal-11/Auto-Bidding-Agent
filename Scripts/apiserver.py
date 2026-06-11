from flask import Flask, jsonify, request
import threading, sys
from datetime import datetime

sys.path.insert(0, r"e:\Auto Bidding Bot\browser_session")
from logger import get_logger

app = Flask(__name__)
log = get_logger("API")
bot_lock = threading.Lock()
bot_results = {}
start_time = datetime.now()

def _run_bot_thread(name: str, bot_func, dry_run: bool = False):
    if not bot_lock.acquire(blocking=False):
        bot_results[name] = {"status": "skipped", "message": "Another bot is already running"}
        return
    try:
        bot_func(dry_run=dry_run)
        bot_results[name] = {"status": "success", "message": f"{name} bot completed", "dry_run": dry_run}
    except Exception as e:
        log.error(f"{name} bot error: {e}")
        bot_results[name] = {"status": "error", "message": str(e)}
    finally:
        bot_lock.release()

@app.route("/run/linkedin", methods=["POST"])
def run_linkedin():
    from linkedin_bot import run
    dry_run = request.args.get("dry_run", "false").lower() == "true"
    if bot_lock.locked():
        return jsonify({"status": "skipped", "message": "Another bot is already running"}), 200
    t = threading.Thread(target=_run_bot_thread, args=("linkedin", run, dry_run), daemon=True)
    t.start()
    log.info(f"LinkedIn bot started (dry_run={dry_run})")
    return jsonify({"status": "started", "message": "LinkedIn bot started in background", "dry_run": dry_run}), 200

@app.route("/run/twitter", methods=["POST"])
def run_twitter():
    from twitter_bot import run
    dry_run = request.args.get("dry_run", "false").lower() == "true"
    if bot_lock.locked():
        return jsonify({"status": "skipped", "message": "Another bot is already running"}), 200
    t = threading.Thread(target=_run_bot_thread, args=("twitter", run, dry_run), daemon=True)
    t.start()
    log.info(f"Twitter bot started (dry_run={dry_run})")
    return jsonify({"status": "started", "message": "Twitter bot started in background", "dry_run": dry_run}), 200

@app.route("/result/<name>", methods=["GET"])
def get_result(name):
    return jsonify(bot_results.get(name, {"status": "not_run", "message": "No result yet"}))

@app.route("/status", methods=["GET"])
def status():
    from dedup import count_today
    uptime = str(datetime.now() - start_time).split(".")[0]
    return jsonify({
        "status": "running",
        "uptime": uptime,
        "linkedin_today": count_today("linkedin"),
        "twitter_today": count_today("twitter"),
        "bot_busy": bot_lock.locked()
    })

@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "uptime": str(datetime.now() - start_time).split(".")[0]}), 200

if __name__ == "__main__":
    log.info("API Server starting on http://localhost:8080")
    log.info("Endpoints: POST /run/linkedin | POST /run/twitter | GET /status | GET /health")
    app.run(host="0.0.0.0", port=8080, debug=False, threaded=True)
