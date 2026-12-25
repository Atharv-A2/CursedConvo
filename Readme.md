# **CursedConvo: A Real-Time Chat Application**

Welcome to **CursedConvo**, a real-time chat application built with **Django**, **Django Channels**, and **WebSockets**. This project allows multiple users to join a chat room, send messages in real-time, and view a list of online members.

---

## **Features**

- **Real-Time Chat:** Send and receive messages instantly using WebSockets.
- **Private Rooms:** Create a room with a random name and share its link or code. No sign-up needed.
- **24-Hour Expiry:** A room and its messages are deleted 24 hours after the last message.
- **Saved History:** The last 50 messages in a room are shown on joining.
- **Online Members List:** View a real-time list of users currently online.
- **Username Validation:** Prevent duplicate usernames from joining the chat.
- **Candlelit Dark Theme:** Each room's candle burns down over 24 hours and every message relights it. Works on phones too.
- **Typing and Presence:** See who is typing, and when people join or leave.
- **Message Timestamps:** Each message includes the date and time it was sent.
- **User Colors:** Each name gets its own avatar color, the same on everyone's screen.
- **Emoji Support:** Type any emoji, or choose one from the built-in picker.

---

## **Tech Stack**

- **Backend:** Django, Django Channels, Python
- **Frontend:** HTML, CSS, JavaScript
- **WebSocket Protocol:** Real-time bidirectional communication(Django ASGI)
- **Database:** SQLite locally, PostgreSQL in production
- **Deployment:** Daphne (ASGI server) on Render, with a Neon database

---

## **Getting Started**

### **Step 1: Clone the Repository**

Clone the repository to your local machine:

```bash
git clone https://github.com/Atharv-A2/CursedConvo.git
cd CursedConvo
```

---

### **Step 2: Set Up the Virtual Environment**

Create and activate a virtual environment:

```bash
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
```

---

### **Step 3: Install Dependencies**

Install the required Python packages:

```bash
pip install -r requirements.txt
```

---

### **Step 4: Configure the Application**

1. Verify the `CHANNEL_LAYERS` setting in `settings.py` to use InMemory Channel:

   ```python
   CHANNEL_LAYERS = {
      "default": {
         "BACKEND": "channels.layers.InMemoryChannelLayer",
      },
   }
   ```

2. Apply database migrations:
   ```bash
   python manage.py migrate
   ```

---

### **Step 5: Run the Application**

Start the Django development server with Daphne:

```bash
daphne CursedConvo.asgi:application
```

---

### **Step 6: Access the Application**

Open your browser and navigate to:

```
http://127.0.0.1:8000/chat/
```

---

## **Deployment**

The app runs on [Render](https://render.com) with a [Neon](https://neon.com) PostgreSQL database. `render.yaml` describes the service.

1. Create a Neon project in **AWS Singapore**, the same region as in `render.yaml`, and copy its connection string.
2. In Render, choose **New > Blueprint**, connect this repository and pick the branch to deploy.
3. Paste the connection string when asked for `DATABASE_URL`. Render generates `SECRET_KEY` itself.

Run one instance only: online users and live messages are kept in that process's memory.

---

## **How It Works**

### **1. Create or Join a Room**

- Click **Create room**, then **Share link** to invite people. To join one, open its link or enter its code.
- Enter a username that is unique in that room, or roll a random one.
- If the username is already taken, you'll be prompted to choose a different one.

### **2. Send Multiple and Consequent Messages**

- Type your message in the input box and press **Enter** or click **Send**.
- Your message will be broadcast to all users in the chat room.

### **3. View Online Members**

- The list of online members is displayed in the right-hand panel.
- The list updates in real-time as users join or leave the chat.

---

## **Project Structure**

```
CursedConvo/
├── ChatIt/                      # Django app for chat functionality
│   ├── consumers.py           # WebSocket consumers
│   ├── routing.py             # WebSocket routing
│   ├── templates/             # HTML templates
│   └── views.py               # Django views
├── CursedConvo/               # Django project settings
│   ├── asgi.py                # ASGI configuration
│   ├── settings.py            # Django settings
│   └── urls.py                # URL routing
├── requirements.txt           # Python dependencies
├── screenshots                # Screenshots attached
└── README.md                  # Project documentation
```

---

## **Screenshots**

1. **Chat Room:**
   ![Chat Room](screenshots/chat_room.png)

2. **Username Popup:**
   ![Username Popup](screenshots/username_popup.png)

---

## **Future Enhancements**

- **Private Messaging:** Allow users to send private messages to each other.
- **User Roles:** Implement roles like admin, moderator, and user.
- **Kick-out Feature:** Malicious User can be Kicked out by the Admin or Moderator.

---

## **Contributing**

Contributions are welcome! If you'd like to contribute, please follow these steps:

1. Fork the repository.
2. Create a new branch (`git checkout -b feature/YourFeatureName`).
3. Commit your changes (`git commit -m 'Add some feature'`).
4. Push to the branch (`git push origin feature/YourFeatureName`).
5. Open a pull request.

---

## **License**

This project is licensed under the MIT License. See the [LICENSE](LICENSE) file for details.

---

## **Acknowledgments**

- **Django Channels:** For enabling WebSocket support in Django.
- **WebSockets:** For providing a Channel for Asynchronous Monitoring and management.
- **Daphne:** For serving the ASGI application.

---

Together I make a platform to go to Hell through those CursedConvos! 🚀🔥☠
