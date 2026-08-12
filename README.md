# ✨ Advanced Todo App

A feature‑rich, production‑ready task management application built with Django. It combines powerful functionality with a modern, engaging interface — including 3D animations, voice input, analytics, and more.

## ✨ Features

- **User Authentication** – Signup, login, logout
- **Full CRUD** – Create, edit, delete, toggle completion
- **Drag & Drop** – Reorder tasks intuitively
- **Subtasks** – Break tasks into smaller checklist items
- **Recurring Tasks** – Daily, weekly, monthly repeats
- **Voice Input** – Add tasks by speaking (Web Speech API)
- **Batch Operations** – Bulk delete / complete multiple tasks
- **Smart Due Dates** – Natural language parsing (“tomorrow”, “next monday”)
- **Calendar View** – See tasks on an interactive month grid (FullCalendar)
- **Analytics Dashboard** – Charts for completion rate, priority & category distribution (Chart.js)
- **Export to CSV** – Download all tasks
- **Email Reminders** – Automatic notifications for upcoming due dates
- **Browser Notifications** – Overdue task alerts
- **Dark / Light Theme** – Persistent theme toggle
- **3D Animated Background** – Rotating torus knot with particle system (Three.js)
- **Glass‑morphism UI** – Modern, responsive design (Bootstrap 5)
- **Keyboard Shortcuts** – Power‑user navigation
- **REST API** – Ready for mobile app integration (Django REST Framework)

## 🛠️ Tech Stack

- **Backend**: Django 5.1, Python 3.12
- **Frontend**: Bootstrap 5, JavaScript (ES6)
- **Database**: SQLite (development), PostgreSQL (production)
- **3D Graphics**: Three.js
- **Charts**: Chart.js
- **Calendar**: FullCalendar
- **Drag & Drop**: SortableJS

## 📦 Installation (Local Development)

1. **Clone the repository**
   ```bash
   git clone https://github.com/yourusername/todo-app.git
   cd todo-app
2. Create and activate a virtual environment
    python -m venv venv
   venv\Scripts\activate      # Windows
3.  Install dependencies
     pip install -r requirements.txt
4.  Configure environment variables
     cp .env.example .env
     # edit .env: set DJANGO_SECRET_KEY, DJANGO_ALLOWED_HOSTS, email credentials
     # DEBUG defaults to False; set DJANGO_DEBUG=True only for local development
5.  Set up the database
     python manage.py migrate
6.  Run the development server
    python manage.py runserver

 🙏 Acknowledgements
      Django
      Bootstrap
      Three.js
      Chart.js
      FullCalendar
      SortableJS
      Font Awesome / Bootstrap Icons
