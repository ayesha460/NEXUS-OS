# NEXUS OS 2.0
### Intelligent Operating System Resource Management and Performance Optimization Platform

<p align="center">
  <strong>A Web-Based Operating System Simulation, Resource Management and Performance Analytics Platform</strong>
</p>

<p align="center">
  <a href="https://nexus-os-91xd.onrender.com">Live Demo</a> •
  <a href="https://github.com/ayesha460/NEXUS-OS">GitHub Repository</a>
</p>

---

## 📌 Project Overview

**NEXUS OS 2.0** is an intelligent, web-based Operating System resource management and performance optimization platform developed to demonstrate important operating system concepts through an interactive interface.

The platform brings together CPU scheduling, memory management, deadlock handling, file system operations, process management, system monitoring, and performance analytics in one centralized application.

It provides interactive laboratories and analytical dashboards that help users understand how operating systems manage resources, execute processes, handle memory allocation, and monitor system performance.

The project combines Operating System fundamentals with modern web technologies to create an educational and practical simulation environment.

## 🎯 Objectives

- Demonstrate fundamental Operating System concepts through interactive modules.
- Implement and compare multiple CPU scheduling algorithms.
- Simulate memory allocation and page replacement techniques.
- Demonstrate deadlock avoidance using Banker's Algorithm.
- Provide a sandbox-based file system explorer.
- Monitor and visualize system resource utilization.
- Generate analytical reports and performance summaries.
- Provide a centralized and user-friendly interface for OS resource management.

## ✨ Key Features

### 1. Interactive Dashboard
- Centralized system overview.
- Resource utilization visualizations.
- Key performance indicators.
- Interactive charts.

### 2. System Monitoring
- CPU utilization monitoring.
- Memory usage monitoring.
- Network activity visualization.
- Real-time dashboard updates when local monitoring is enabled.

### 3. Process Management
- Process information and management interface.
- Process-related monitoring.
- Process resource utilization overview.

### 4. CPU Scheduling Laboratory

Implements six CPU scheduling algorithms:

- First Come First Serve (FCFS)
- Shortest Job First (SJF)
- Shortest Remaining Time First (SRTF)
- Priority Scheduling – Non-Preemptive
- Priority Scheduling – Preemptive
- Round Robin (RR)

The module helps compare process execution and scheduling results.

### 5. Memory Management Laboratory

Includes:

**Paging and Address Translation**
- Page-based memory management.
- Logical address translation.

**Page Replacement Algorithms**
- FIFO (First In First Out)
- LRU (Least Recently Used)
- Optimal Page Replacement

**Contiguous Memory Allocation**
- First Fit
- Best Fit
- Worst Fit

### 6. Deadlock Management

- Banker's Algorithm implementation.
- Safe-state detection.
- Safe sequence calculation.
- Resource allocation analysis.

### 7. File System Explorer

- Interactive file system explorer.
- Sandbox-based file operations.
- File and folder management interface.

### 8. Performance Analytics

- CPU average and peak utilization.
- Memory average and peak utilization.
- Disk average and peak utilization.
- Historical performance trends.
- Hourly and daily summary rollups.
- Custom date and time filtering.

### 9. AI Insights

- Intelligent performance insights.
- Resource utilization analysis.
- System optimization suggestions.

### 10. System Information

- System information dashboard.
- Hardware and operating environment details.
- Resource-related information.

### 11. Reports and Export

- System Health Report.
- Resource Utilization Report.
- Process Summary Report.
- Performance reporting interface.

### 12. User Authentication and Settings

- Login and registration interface.
- User settings.
- Application configuration.

---

## 🛠️ Technology Stack

| Category | Technologies |
|---|---|
| Frontend | HTML5, CSS3, JavaScript |
| Backend | Python, Flask |
| Database | SQLite |
| System Monitoring | psutil |
| Data Processing | NumPy, SciPy |
| Charts | Chart.js |
| API | Flask-CORS |
| Testing | Pytest |
| Deployment | Render |
| Version Control | Git and GitHub |
| Development Environment | Ubuntu 24.04 (WSL2) |

## 🏗️ Project Architecture

NEXUS OS 2.0 follows a modular architecture that separates the frontend, backend, operating system modules, database, and supporting components.

```text
NEXUS-OS/
│
├── ai_engine/
│
├── backend/
│   ├── app.py
│   ├── config.py
│   ├── models/
│   └── routes/
│
├── container_runtime/
│
├── database/
│
├── docs/
│   └── screenshots/
│
├── frontend/
│   ├── index.html
│   ├── css/
│   └── js/
│
├── os_engine/
│
├── tests/
│
├── nexus_sandbox/
│
├── requirements.txt
├── run.py
└── README.md
```

*Note: The directory overview highlights the main project components; individual files and subfolders may vary.*

## ⚙️ Installation and Setup

### Prerequisites

- Python 3.10 or above
- Git
- Ubuntu / Linux or a compatible development environment
- pip

### Step 1: Clone the Repository

```bash
git clone https://github.com/ayesha460/NEXUS-OS.git
```

### Step 2: Navigate to the Project

```bash
cd NEXUS-OS
```

### Step 3: Create a Virtual Environment

```bash
python3 -m venv .venv
```

### Step 4: Activate the Virtual Environment

```bash
source .venv/bin/activate
```

### Step 5: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 6: Run the Application

```bash
python run.py
```

### Step 7: Open in Browser

Visit:

```text
http://localhost:5000
```

The application should now be accessible locally.

---

## 🧪 Testing and Validation

The project was tested using automated test cases and module-level functional validation.

### Automated Testing

```bash
pytest -q
```

**Latest recorded test result:**

- Total automated tests passed: 28
- Test status: Passed

### Module-Level Validation

| Module | Validation |
|---|---|
| CPU Scheduling | Six scheduling algorithms tested |
| Memory Management | Paging, page replacement and allocation tested |
| Deadlock Management | Banker's Algorithm and safe sequence validated |
| File System Explorer | Functional checks completed |
| Performance Analytics | Charts and historical summaries checked |
| Dashboard | Dashboard charts and visualizations checked |

## 🌐 Live Deployment

The application is deployed on Render.

**Live Website:**  
https://nexus-os-91xd.onrender.com

**GitHub Repository:**  
https://github.com/ayesha460/NEXUS-OS

*Deployment note: The hosted version uses a free deployment environment. Its local SQLite data and file-system changes may not persist across service restarts or redeployments. Local system monitoring features may also differ from the hosted environment.*

## 📸 Project Screenshots

### 1. Main Dashboard
![Dashboard](docs/screenshots/01-dashboard.png)

### 2. Dashboard Monitoring
![Dashboard Monitoring](docs/screenshots/02-dashboard-monitoring.png)

### 3. Process Management
![Process Management](docs/screenshots/03-process.png)

### 4. CPU Scheduling
![CPU Scheduling](docs/screenshots/04-scheduling.png)

### 5. CPU Scheduling – Second View
![CPU Scheduling Second View](docs/screenshots/05-scheduling-2.png)

### 6. Memory Management
![Memory Management](docs/screenshots/06-memory.png)

### 7. Deadlock Management
![Deadlock Management](docs/screenshots/07-deadlock.png)

### 8. Deadlock Management – Second View
![Deadlock Second View](docs/screenshots/08-deadlock-2.png)

### 9. File System Explorer
![File System Explorer](docs/screenshots/09-filesystem.png)

### 10. Performance Analytics
![Performance Analytics](docs/screenshots/10-performance.png)

### 11. AI Insights
![AI Insights](docs/screenshots/11-insights.png)

### 12. System Information
![System Information](docs/screenshots/12-system-info.png)

### 13. Reports
![Reports](docs/screenshots/13-reports.png)

### 14. Settings
![Settings](docs/screenshots/14-settings.png)

---

## 🚀 Future Enhancements

- Persistent cloud database integration.
- Advanced predictive resource analytics.
- Enhanced AI-based optimization recommendations.
- Advanced process scheduling comparisons.
- More detailed system performance reports.
- Improved cloud-based monitoring capabilities.
- Additional operating system simulation modules.

## 🎓 Academic Project

**Project Title:** NEXUS OS 2.0 – Intelligent Operating System Resource Management and Performance Optimization Platform

**Domain:** Operating Systems

**Project Type:** Web-Based Application and OS Simulation Platform

**Purpose:** Academic learning, practical implementation, and demonstration of Operating System concepts.

## 👩‍💻 Author

**Ayesha Rohilla**

B.Tech – Computer Science and Engineering (Artificial Intelligence and Machine Learning)

K.R. Mangalam University

GitHub: [@ayesha460](https://github.com/ayesha460)

---

<p align="center">
  <strong>NEXUS OS 2.0</strong><br>
  Bringing Operating System Concepts to an Interactive Platform.
</p>
