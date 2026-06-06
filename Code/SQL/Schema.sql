create database if not exists dorm default character set
utf8mb4 collate utf8mb4_unicode_ci;

use dorm;

drop table if exists Accommodation_Record_Archive;
drop table if exists Accommodation_Fee_Archive;
drop table if exists Student_Archive;
drop table if exists Maintenance_Record;
drop table if exists Utility_Bill;
drop table if exists Accommodation_Record;
drop table if exists Accommodation_Fee;
drop table if exists Student;
drop table if exists Room;
drop table if exists Building;
drop table if exists Admin;

create table if not exists Admin(
    Admin_ID INT auto_increment primary key,
    Username VARCHAR(50) not null unique,
    Password VARCHAR(255) not null,
    Name VARCHAR(50) not null
);

create table if not exists Building(
    Building_ID INT auto_increment primary key,
    Name VARCHAR(50) not null,
    Admin_ID INT,
    foreign key (Admin_ID) references Admin(Admin_ID)
);

create table if not exists Room(
    Room_ID INT auto_increment primary key,
    Building_ID INT,
    Room_Number INT,
    Capacity INT check (Capacity in (1, 2, 4)),
    Current_Count INT default 0 check (Current_Count >= 0),
    unique (Building_ID, Room_Number),
    foreign key (Building_ID) references Building(Building_ID),
    constraint room_chk1
  	check (Current_Count <= Capacity)
);

create table if not exists Student(
    Student_ID INT primary key,
    Username VARCHAR(50) not null unique,
    Password VARCHAR(255) not null,
    Name VARCHAR(50) not null,
    Gender CHAR(2) check (Gender in ('男', '女')),
    Birth Date,
    Room_ID INT,
    foreign key (Room_ID) references Room(Room_ID)
);

create table if not exists Accommodation_Record(
    Record_ID INT auto_increment primary key,
    Student_ID INT,
    Room_ID INT,
    Check_in_Date DATE not null,
    Check_out_Date DATE,
    State VARCHAR(20) check (State in ('在住', '已退宿')),
    foreign key (Student_ID) references Student(Student_ID),
    foreign key (Room_ID) references Room(Room_ID),
    constraint ar_chk1
  	check (Check_in_Date <= Check_out_Date)
);

create table if not exists Accommodation_Fee(
    Fee_ID INT auto_increment primary key,
    Student_ID INT not null,
    Academic_Year VARCHAR(20) not null,
    Semester VARCHAR(20),
    Amount_Due DECIMAL(10, 2) not null check (Amount_Due >= 0),
    Amount_Paid DECIMAL(10, 2) default (0.00) check (Amount_Paid >= 0),
    Date_Due DATE,
    Date_Paid DATE,
    State VARCHAR(20) default '未缴纳' check (State in ('未缴纳', '已缴清', '部分缴纳')),
    foreign key (Student_ID) references Student(Student_ID),
    constraint af_chk1
  	check (Amount_Paid <= Amount_Due),
  	constraint af_chk2
  	check ((Date_Paid is null) or (Date_Paid <= Date_Due))
);

create table if not exists Utility_Bill(
    Bill_ID INT auto_increment primary key,
    Room_ID INT,
    Month Date,
    Amount_Due DECIMAL(10,2) not null check (Amount_Due >= 0),
    Date_Paid Date,
    State VARCHAR(20) default '未支付' check (State in ('未支付', '已支付')),
    foreign key (Room_ID) references Room(Room_ID),
    constraint ub_chk1
  	check ((Date_Paid is null) or (Date_Paid >= Month))
);

create table if not exists Maintenance_Record(
    Record_ID INT auto_increment primary key,
    Room_ID INT,
    Issue_Type VARCHAR(255),
    State VARCHAR(20) default '待处理' check (State in ('待处理', '处理中', '已处理')),
    foreign key (Room_ID) references Room(Room_ID)
);

create table if not exists Student_Archive(
    Student_ID INT primary key,
    Username VARCHAR(50),
    Name VARCHAR(50) not null,
    Gender CHAR(2),
    Birth Date,
    Archive_Date DATE default (CURRENT_DATE),
    Reason VARCHAR(20)  default '毕业' check (Reason in ('毕业', '休学', '退学'))
);

create table if not exists Accommodation_Fee_Archive(
    Fee_ID INT primary key,
    Student_ID INT not null,
    Academic_Year VARCHAR(20) not null,
    Semester VARCHAR(20),
    Amount_Due DECIMAL(10, 2) not null check (Amount_Due >= 0),
    Amount_Paid DECIMAL(10, 2) default 0.00 check (Amount_Paid >= 0),
    Date_Due DATE,
    Date_Paid DATE,
    State VARCHAR(20) check (State in ('未缴纳', '已缴清', '部分缴纳')),
    foreign key (Student_ID) references Student_Archive(Student_ID),
    constraint afa_chk1
  	check (Amount_Paid <= Amount_Due)
);

create table if not exists Accommodation_Record_Archive(
    Record_ID INT primary key,
    Student_ID INT,
    Room_ID INT,
    Check_in_Date DATE not null,
    Check_out_Date DATE
);
