SELECT Follow_Up_Status, COUNT(DISTINCT User_Key) AS Users FROM Dim_User GROUP BY Follow_Up_Status;
SELECT SUM(Completed_Count) AS Completed, SUM(Missed_Count) AS Missed, SUM(Cancelled_Count) AS Cancelled, SUM(Rescheduled_Count) AS Rescheduled FROM Fact_Healthcare_Utilization;
SELECT u.Reminder_Opt_In, COUNT(*) AS Appts, ROUND(AVG(f.Reminder_Sent_Count), 2) AS Avg_Reminders, ROUND(CAST(SUM(f.Completed_Count) AS REAL) / COUNT(*), 3) AS Completion_Rate
FROM Fact_Healthcare_Utilization f JOIN Dim_User u ON f.User_Key = u.User_Key GROUP BY u.Reminder_Opt_In;
