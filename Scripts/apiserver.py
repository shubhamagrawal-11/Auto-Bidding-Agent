from flask import Flask, jsonify
import threading, sys

sys.path.insert(0, r"e:\Auto Bidding Bot\browser_session")

app = Flask(__name__)
bot_lock = threading.Lock()
bot_results = {}  # store results from background threads

def _run_bot_thread(name: str, bot_func):
    if not bot_lock.acquire(blocking=False):
        bot_results[name] = {"status": "skipped", "message": "Another bot is already running"}
        return
    try:
        bot_func()
        bot_results[name] = {"status": "success", "message": f"{name} bot completed"}
    except Exception as e:
        bot_results[name] = {"status": "error", "message": str(e)}
    finally:
        bot_lock.release()

@app.route("/run/linkedin", methods=["POST"])
def run_linkedin():
    from linkedin_bot import run
    if bot_lock.locked():
        return jsonify({"status": "skipped", "message": "Another bot is already running"}), 200
    t = threading.Thread(target=_run_bot_thread, args=("linkedin", run), daemon=True)
    t.start()
    return jsonify({"status": "started", "message": "LinkedIn bot started in background"}), 200

@app.route("/run/twitter", methods=["POST"])
def run_twitter():
    from twitter_bot import run
    if bot_lock.locked():
        return jsonify({"status": "skipped", "message": "Another bot is already running"}), 200
    t = threading.Thread(target=_run_bot_thread, args=("twitter", run), daemon=True)
    t.start()
    return jsonify({"status": "started", "message": "Twitter bot started in background"}), 200

@app.route("/result/<name>", methods=["GET"])
def get_result(name):
    result = bot_results.get(name, {"status": "not_run", "message": "No result yet"})
    return jsonify(result)

@app.route("/status", methods=["GET"])
def status():
    from dedup import count_today
    return jsonify({
        "status": "running",
        "linkedin_today": count_today("linkedin"),
        "twitter_today": count_today("twitter"),
        "bot_busy": bot_lock.locked()
    })

if __name__ == "__main__":
    print("[API] Server running on http://localhost:8080")
    print("[API] Endpoints:")
    print("  POST /run/linkedin")
    print("  POST /run/twitter")
    print("  GET  /status")
    print("  GET  /result/linkedin")
    print("  GET  /result/twitter")
    app.run(host="0.0.0.0", port=8080, debug=False, threaded=True)
