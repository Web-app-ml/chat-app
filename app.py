from flask import Flask, render_template, request
from flask_socketio import SocketIO, send, emit
from datetime import datetime
from threading import Timer

app = Flask(__name__)
app.config['SECRET_KEY'] = 'secret!'
socketio = SocketIO(app)

online_users = 0
messages = []          # chat history
user_sessions = {}     # uid -> sid (active connection for that uid)
usernames = {}         # uid -> username


@app.route("/")
def index():
    return render_template("index.html")


@socketio.on('connect')
def handle_connect():
    global online_users
    online_users += 1
    emit("user_count", online_users, broadcast=True)

    # sirf chat history bhejna (joined msg nahi)
    emit("chat_history", messages)


@socketio.on("join")
def handle_join(data):
    """
    data = {"user": "Soumyadip", "uid": "abc123xyz"}
    """
    uid = data.get("uid")
    username = data.get("user", "Guest")

    # check karo kya same uid already connected hai (refresh case)
    already_online = uid in user_sessions

    # update session mapping
    user_sessions[uid] = request.sid
    usernames[uid] = username

    # agar user pehli baar aa raha hai (refresh nahi)
    if not already_online:
        system_msg = {
            "user": "System",
            "text": f"{username} joined the chat!",
            "time": current_time()
        }
        messages.append(system_msg)
        send(system_msg, broadcast=True)


@socketio.on('disconnect')
def handle_disconnect():
    global online_users
    online_users -= 1
    emit("user_count", online_users, broadcast=True)

    # check kaunsa uid is sid se linked hai
    uid = None
    for k, v in list(user_sessions.items()):
        if v == request.sid:
            uid = k
            break

    if uid:
        username = usernames.get(uid, "A user")

        # sid remove karo
        user_sessions.pop(uid, None)

        # ✅ delay ke sath check karo ki kya same user ka koi aur session hai
        def check_user_left():
            if uid not in user_sessions:
                usernames.pop(uid, None)
                system_msg = {
                    "user": "System",
                    "text": f"{username} left the chat!",
                    "time": current_time()
                }
                messages.append(system_msg)
                send(system_msg, broadcast=True)

        Timer(1.0, check_user_left).start()  # 1 sec delay


@socketio.on("message")
def handle_message(data):
    """
    data = {"user": "Soumyadip", "text": "Hello!"}
    """
    msg = {
        "user": data["user"],
        "text": data["text"],
        "time": current_time()
    }

    messages.append(msg)
    if len(messages) > 50:   # last 50 messages only
        messages.pop(0)

    send(msg, broadcast=True)


def current_time():
    return datetime.now().strftime("%H:%M:%S")


if __name__ == "__main__":
    socketio.run(app, host="0.0.0.0", port=5000)
