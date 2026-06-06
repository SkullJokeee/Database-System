
use dorm;

drop view if exists View_Student_Accommodation;
drop view if exists View_Admin_Buidling;
drop view if exists View_Maintenance_Detail;
drop view if exists View_Student_Debt;

create view View_Student_Accommodation as  -- 学生学号 + 学生姓名 + 楼栋房间信息
select
    s.Student_ID,
    s.Name as Student_Name,
    b.Name as Building_Name,
    r.Room_ID,
    r.Room_Number
from 
    Student s 
    left join Room r on s.Room_ID = r.Room_ID
	left join Building b on r.Building_ID = b.Building_ID;
	

create view View_Admin_Buidling as  -- 管理员 + 楼栋名 + 房间信息
select
    r.Room_Number,
    r.Current_Count,
    r.Capacity,
	b.Name as Building_Name,
    a.Name as Admin_Name,
    a.Admin_ID as Admin_ID
from 
    Room r
	join Building b on r.Building_ID = b.Building_ID
	join Admin a on a.Admin_ID = b.Admin_ID;
	

create view View_Maintenance_Detail as -- 维修记录 + 房间楼栋
select 
    m.Record_ID, 
    m.Issue_Type, 
    m.State,
    r.Room_Number, 
    b.Name as Building_Name, 
    b.Admin_ID
from Maintenance_Record m
	join Room r on m.Room_ID = r.Room_ID
	join Building b on r.Building_ID = b.Building_ID;
	

create view View_Student_Debt as
select 
    Student_ID,
    SUM(Amount_Due - Amount_Paid) as Total_Debt
from Accommodation_Fee
	where State != '已缴清'
	group by Student_ID;