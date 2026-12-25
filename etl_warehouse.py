import sqlite3
import pandas as pd

DB_PATH = "data/prenatal_dw.sqlite"
RAW_PATH = "data/synthetic_appointments_raw.csv"

df = pd.read_csv(RAW_PATH)
dt = pd.to_datetime(df["Scheduled_Date"])
df["Date_Key"] = dt.dt.strftime("%Y%m%d").astype(int)
df["Day"] = dt.dt.day
df["Month"] = dt.dt.month
df["Quarter"] = dt.dt.quarter
df["Year"] = dt.dt.year

df["Age_Group_Clean"] = df["Age_Group"].fillna("Unknown")
df["Region_Group_Clean"] = df["Region_Group"].fillna("Unknown")
df["Trimester_Clean"] = df["Trimester"].fillna("Unknown")

conn = sqlite3.connect(DB_PATH)
cur = conn.cursor()
cur.executescript("""
DROP TABLE IF EXISTS Fact_Healthcare_Utilization;
DROP TABLE IF EXISTS Dim_User;
DROP TABLE IF EXISTS Dim_Date;
DROP TABLE IF EXISTS Dim_Healthcare_Service;
DROP TABLE IF EXISTS Dim_Pregnancy_Stage;
DROP TABLE IF EXISTS Dim_Appointment_Status;

CREATE TABLE Dim_User (
    User_Key TEXT PRIMARY KEY, Age_Group TEXT, Region_Group TEXT,
    Reminder_Opt_In TEXT, Follow_Up_Status TEXT
);
CREATE TABLE Dim_Date (
    Date_Key INTEGER PRIMARY KEY, Full_Date TEXT, Day INTEGER,
    Month INTEGER, Quarter INTEGER, Year INTEGER
);
CREATE TABLE Dim_Healthcare_Service (
    Service_Key INTEGER PRIMARY KEY AUTOINCREMENT, Service_Type TEXT, Service_Category TEXT,
    UNIQUE(Service_Type, Service_Category)
);
CREATE TABLE Dim_Pregnancy_Stage (
    Stage_Key INTEGER PRIMARY KEY AUTOINCREMENT, Trimester TEXT UNIQUE, Stage_Description TEXT
);
CREATE TABLE Dim_Appointment_Status (
    Status_Key INTEGER PRIMARY KEY AUTOINCREMENT, Status_Name TEXT UNIQUE
);
CREATE TABLE Fact_Healthcare_Utilization (
    Appointment_Key TEXT PRIMARY KEY,
    User_Key TEXT REFERENCES Dim_User(User_Key),
    Date_Key INTEGER REFERENCES Dim_Date(Date_Key),
    Service_Key INTEGER REFERENCES Dim_Healthcare_Service(Service_Key),
    Stage_Key INTEGER REFERENCES Dim_Pregnancy_Stage(Stage_Key),
    Status_Key INTEGER REFERENCES Dim_Appointment_Status(Status_Key),
    Appointment_Count INTEGER, Completed_Count INTEGER, Missed_Count INTEGER,
    Cancelled_Count INTEGER, Rescheduled_Count INTEGER, Delay_Days REAL,
    Reminder_Sent_Count INTEGER
);
""")

dim_user = df[["User_Key", "Age_Group_Clean", "Region_Group_Clean", "Reminder_Opt_In", "Follow_Up_Status"]].drop_duplicates("User_Key")
dim_user.columns = ["User_Key", "Age_Group", "Region_Group", "Reminder_Opt_In", "Follow_Up_Status"]
dim_user.to_sql("Dim_User", conn, if_exists="append", index=False)

dim_date = df[["Date_Key", "Scheduled_Date", "Day", "Month", "Quarter", "Year"]].drop_duplicates("Date_Key")
dim_date.columns = ["Date_Key", "Full_Date", "Day", "Month", "Quarter", "Year"]
dim_date.to_sql("Dim_Date", conn, if_exists="append", index=False)

df[["Service_Type", "Service_Category"]].drop_duplicates().to_sql("Dim_Healthcare_Service", conn, if_exists="append", index=False)

stages = [("First", "1st Trimester"), ("Second", "2nd Trimester"), ("Third", "3rd Trimester"), ("Unknown", "Not Provided")]
pd.DataFrame(stages, columns=["Trimester", "Stage_Description"]).to_sql("Dim_Pregnancy_Stage", conn, if_exists="append", index=False)

pd.DataFrame([(s,) for s in ["Completed", "Missed", "Cancelled", "Rescheduled"]], columns=["Status_Name"]).to_sql("Dim_Appointment_Status", conn, if_exists="append", index=False)

svc_map = pd.read_sql("SELECT Service_Key, Service_Type, Service_Category FROM Dim_Healthcare_Service", conn)
stg_map = pd.read_sql("SELECT Stage_Key, Trimester FROM Dim_Pregnancy_Stage", conn)
sts_map = pd.read_sql("SELECT Status_Key, Status_Name FROM Dim_Appointment_Status", conn)

fact = df.drop_duplicates("Appointment_Key").merge(
    svc_map, on=["Service_Type", "Service_Category"], how="left"
).merge(
    stg_map, left_on="Trimester_Clean", right_on="Trimester", how="left"
).merge(
    sts_map, left_on="Appointment_Status", right_on="Status_Name", how="left"
)
fact["Appointment_Count"] = 1
fact["Completed_Count"] = (fact["Appointment_Status"] == "Completed").astype(int)
fact["Missed_Count"] = (fact["Appointment_Status"] == "Missed").astype(int)
fact["Cancelled_Count"] = (fact["Appointment_Status"] == "Cancelled").astype(int)
fact["Rescheduled_Count"] = (fact["Appointment_Status"] == "Rescheduled").astype(int)

fact[[
    "Appointment_Key", "User_Key", "Date_Key", "Service_Key", "Stage_Key", "Status_Key",
    "Appointment_Count", "Completed_Count", "Missed_Count", "Cancelled_Count",
    "Rescheduled_Count", "Delay_Days", "Reminder_Sent_Count"
]].to_sql("Fact_Healthcare_Utilization", conn, if_exists="append", index=False)

pd.read_sql("""
    SELECT f.Appointment_Key, u.Age_Group, u.Region_Group, u.Reminder_Opt_In, u.Follow_Up_Status,
           d.Month, d.Quarter, d.Year, s.Service_Type, s.Service_Category, p.Trimester,
           f.Reminder_Sent_Count, f.Delay_Days, st.Status_Name AS Appointment_Status
    FROM Fact_Healthcare_Utilization f
    JOIN Dim_User u ON f.User_Key = u.User_Key
    JOIN Dim_Date d ON f.Date_Key = d.Date_Key
    JOIN Dim_Healthcare_Service s ON f.Service_Key = s.Service_Key
    JOIN Dim_Pregnancy_Stage p ON f.Stage_Key = p.Stage_Key
    JOIN Dim_Appointment_Status st ON f.Status_Key = st.Status_Key
""", conn).to_csv("data/prenatal_fact_table_v2.csv", index=False)

conn.commit()
conn.close()
print("ETL tamam")
