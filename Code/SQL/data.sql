use dorm;

delete from Accommodation_Record_Archive;
delete from Accommodation_Fee_Archive;
delete from Student_Archive;
delete from Maintenance_Record;
delete from Utility_Bill;
delete from Accommodation_Record;
delete from Accommodation_Fee;
delete from Student;
delete from Room;
delete from Building;
delete from Admin;

alter table Accommodation_Record_Archive auto_increment = 1;
alter table Accommodation_Fee_Archive auto_increment = 1;
alter table Student_Archive auto_increment = 1;
alter table Maintenance_Record auto_increment = 1;
alter table Utility_Bill auto_increment = 1;
alter table Accommodation_Record auto_increment = 1;
alter table Accommodation_Fee auto_increment = 1;
alter table Admin auto_increment = 1;
alter table Student auto_increment = 1;
alter table Room auto_increment = 1;
alter table Building auto_increment = 1;

-- commit;


insert into Admin (Username, Password, Name) 
values ('admin1', 'adminpass1', '管理员一'), ('admin2', 'adminpass2', '管理员二'), ('admin3', 'adminpass3', '管理员三');

insert into building (Name, Admin_ID)
values("1A",1), ("1B",2), ("1C",2), ("1D",2), ("2A",3), ("2B",3);

insert into Room (Room_Number, Building_ID, Capacity, Current_count)
values(101,1,4,4), (102,1,4,3), (103,1,4,0), (301,2,1,1);

insert into Student (Student_ID, Username, Password, Name, Gender, Birth, Room_ID)
values (2023001, 'zhangsan', 'zs123', '张三', '男', '2003-04-09', 2), (2023002, 'lisi', 'ls456', '李四', '女', '2002-10-10', 1), (2023003, 'aaa', 'ww789', '王五', '男', '2004-01-02', 2), (2020001, 'xiaoming', 'xm000', '小明', '男', '2000-06-06', null), (2020002, 'xiaohong', 'xh111', '小红', '女', '2000-05-05', null);

insert into Accommodation_Record (Student_ID, Room_ID, Check_in_Date, Check_out_Date, State) 
values (2023001, 2, '2023-09-01', null, '在住'), (2023002, 1, '2023-09-01', '2024-01-15', '已退宿'), (2023003, 2, '2023-09-01', null, '在住');

insert into Accommodation_Fee (Student_ID, Academic_Year, Semester, Amount_Due, Amount_Paid, Date_Due, Date_Paid, State) 
values (2023001, '2022', '第一学期', 3000.00, 0.00, '2025-10-3', null, '未缴纳'), (2023002, '2022', '第二学期', 3000.00, 3000.00, '2024-7-30', '2023-10-5', '已缴清'), (2023003, '2023', '第一学期', 2500.30, 2000.00, '2025-7-30', null, '部分缴纳');

insert into Utility_Bill (Room_ID, Month, Amount_Due, Date_Paid, State)
values (4, '2023-10-01', 120.50, '2023-10-02', '已支付'), (2, '2021-02-01', 80.00, null, '未支付'), (1, '2025-11-01', 15.25, '2025-11-01', '已支付');

insert into Maintenance_Record (Room_ID, Issue_Type, State) 
values (1, '灯泡故障', '处理中'), (1, '水管漏水', '已处理'), (2, '空调故障', '待处理');

insert into Student_Archive (Student_ID, Username, Name, Gender, Birth, Archive_Date, Reason) 
values (2020001, 'zhaoliu', '赵六', '男', '2000-01-01', '2024-01-10', '退学'), (2020002, 'qianqi', '钱七', '女', '2001-11-11', '2024-01-10', '毕业'), (2021003, 'sunba', '孙八', '男', '2002-02-02', '2024-01-10', '休学');

insert into Accommodation_Fee_Archive (Fee_ID, Student_ID, Academic_Year, Semester, Amount_Due, Amount_Paid, Date_Due, Date_Paid, State) 
values (101, 2020001, '2022', '第一学期', 3000.00, 1500.00, '2023-07-30', '2022-09-05', '部分缴纳'), (102, 2020002, '2022', '第一学期', 3000.00, 3000.00, '2023-07-30', '2022-08-25', '已缴清'), (103, 2020002, '2023', '第一学期', 3000.00, 3000.00, '2024-07-30', '2023-08-20', '已缴清'), (104, 2021003, '2022', '第一学期', 3000.00, 3000.00, '2023-07-30', '2022-08-28', '已缴清');

insert into Accommodation_Record_Archive (Record_ID, Student_ID, Room_ID, Check_in_Date, Check_out_Date) 
values (1013, 2020001, 1, '2022-09-01', '2023-06-30'), (1002, 2020002, 3, '2022-09-01', '2023-06-30'), (1006, 2020002, 5, '2023-06-30', '2024-06-30');


update Student set Password = 'scrypt:32768:8:1$FCiRFaCaonOdA7W6$180619379b6764375eb4130a3ae55ae28b1229b861fe52f97fe72445f521e6c2234fc1be2b725292c0bd345706ab0ded466a3afd9354060a8700baf4609e8da9' WHERE Student_ID = 2023001;
update Student set Password = 'scrypt:32768:8:1$7eB34DZlPIDncjZp$9e8c9586f3098d7c62c6dce0ba16af1bca5f94f5bed5e41a671ab732efa92e77af32ae61c8e40a38323cbd8e536537abe6c1683921b452452fd85e6643649489' WHERE Student_ID = 2023002;
update Student set Password = 'scrypt:32768:8:1$dV9upMMkZAajeiu3$6d79a6d79d666815fb0d59f5431bef182debe739374dbade637a4788954bc68557a33b2cd80abe2650aed69be8ccfe0a136867fe87c89a0a0770a2a20e232482' WHERE Student_ID = 2023003;
update Student set Password = 'scrypt:32768:8:1$D0CDGgFCQ2eVUpAm$3a06001d24615a7b872616a0f87e22783ea2939ba7d01b860f7a1c9a80240dac1df4a6432dd28a601e9e78b2c32c47305b32cadb6bfa2255d56396f83ba75d4f' WHERE Student_ID = 2020001;
update Student set Password = 'scrypt:32768:8:1$VkoiKR5n6JwbAtt7$8716a3c2a91fd2391d06d80b0fcb9e4101757ffd2939abdffbb46d7505526801215db4543c5fcaf3a2c06843103e8edc6adc7824257979156391d08f8aea9892' WHERE Student_ID = 2020002;


update Admin set Password = 'scrypt:32768:8:1$hfIgbV1nsZr3H2os$c7f2e0c8358ade806eb77a61476c0d3ce1fbdf57246f9be4fdd7b56a5b683ca83376d9c7e1020eee672a91c04868e797b32bbcdb3ec5edbff26f281ccb7c034f' WHERE Admin_ID = 1;
update Admin set Password = 'scrypt:32768:8:1$8LqYDodkdu55oybr$4a5cce67a5f2814c3a5114430eea66e845b2b8b4d86b1f2fdadd19df21e8d34ace51323e2cc382074c00e27e5814019be12ec975308bba1f45043ffaebd3df01' WHERE Admin_ID = 2;
update Admin set Password = 'scrypt:32768:8:1$ANxkxzvKkxT8DGK0$e86f4ecfcb73eaaff16b3e53906746cc0940fcf9b3775bcd5d21edc7be2caf4baa5e947b81a552232342a3c6d5505bbc38a61fd21569e3c3c5062f7042aaafd8' WHERE Admin_ID = 3;