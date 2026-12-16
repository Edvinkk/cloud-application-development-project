# Vehicle Maintenance and Expense Tracker

A web app for car owners to keep track of repairs, service history and maintenance costs across multiple vehicles. I built it for the Cloud Application Development module at the National College of Ireland.

## Features

- Add, view, edit and delete vehicles using their registration, make, model, year and mileage.
- Record the date, work carried out, mileage and cost of each service or repair.
- View each vehicle’s history with the latest records first. Edit or delete individual records.
- Check the dashboard for current mileage, total spending and the number of maintenance records.
- Set an optional service mileage and see how many kilometres remain or how far overdue the service is.

Deleting a vehicle also deletes its maintenance records.

## Run locally

Install Git, Python 3.10 and a recent Node.js 22 release with npm. Open the cloned repository in VS Code. Run the following PowerShell commands from the project root, where `requirements.txt` is located.

### 1. Install dependencies

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
npm.cmd --prefix frontend ci
```

### 2. Start the backend

```powershell
.\.venv\Scripts\python.exe -m uvicorn main:app --app-dir backend --reload
```

FastAPI creates the SQLite database at `backend/vehicles.db` on first startup. Open the [interactive API documentation](http://127.0.0.1:8000/docs) to try the endpoints.

### 3. Start the frontend

Leave the backend running. Open a second PowerShell terminal in the project root and run the following command.

```powershell
npm.cmd --prefix frontend run dev -- --port 5173 --strictPort
```

Open [http://localhost:5173](http://localhost:5173). Vite forwards requests under `/api/` to FastAPI on port `8000`.


## Automated tests

The test suite includes 26 backend tests covering the service reminder logic and REST API, plus 10 Playwright tests covering user actions in Chromium.

Run the backend tests from the project root. They use a separate test database.

```powershell
.\.venv\Scripts\python.exe -m pytest backend/tests -v
```

For the browser tests, keep both local servers running and open a third terminal. Install Chromium once, then run the tests. The `--headed` option lets you watch the browser.

```powershell
.\.venv\Scripts\python.exe -m playwright install chromium
.\.venv\Scripts\python.exe -m pytest frontend/tests -v --headed
```

## How the application works

| Component | Role |
| --- | --- |
| [React and Vite](frontend/) | React displays the forms, dashboard and service history. Vite builds the production files in `frontend/dist`. |
| [FastAPI and Pydantic](backend/main.py) | The REST API validates requests, handles CRUD operations and reads and writes SQLite records. |
| [Service reminders](backend/service_reminders.py) | Compares the vehicle’s current mileage with its next service mileage to calculate the status. |
| [Terraform](terraform/) | Provisions the AWS EC2 instance and security group. |

## CI/CD and AWS deployment

[GitHub Actions](https://github.com/Edvinkk/cloud-application-development-project/actions) runs the [CI workflow](.github/workflows/ci.yml) on every push and on pull requests targeting `main`. It runs the backend tests, builds the React frontend and runs the browser tests.

- **Pull requests** run CI only.
- **Pushes to other branches** also validate Terraform and generate a plan for review.
- **Pushes to `main`** trigger the [deployment workflow](.github/workflows/deploy.yml) after CI passes. Terraform applies the saved plan. GitHub Actions uploads the tested release to S3 and uses AWS Systems Manager to install it on EC2.

Nginx serves the built React files on port 80 and forwards `/api/` requests to FastAPI running through Uvicorn on the same instance. Deployment checks verify the homepage, vehicle API and deployed commit ID.

Open the latest successful `main` deployment in GitHub Actions and check the **infrastructure / deploy** summary for the application URL. The public IP can change when the AWS Academy lab restarts.


## Demo limitations

The demo uses HTTP and has no user accounts. Anyone with access can change the records, so use sample data only. SQLite data survives application updates on the same instance. Back up the database before replacing or terminating the instance.
