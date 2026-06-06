use dorm;

drop trigger if exists trg_ar1;
drop trigger if exists trg_ar2;
drop trigger if exists trg_ar3;
drop trigger if exists trg_af1;
drop trigger if exists trg_s1;
drop procedure if exists sp_Swap_Room;
drop procedure if exists sp_Adjust_Fee;

-- 插入住宿信息前核验
DELIMITER //
create trigger trg_ar1
before insert on Accommodation_Record
for each row
begin
    if not exists (
        select 1 
        from Room 
        where Room_ID = new.Room_ID and Capacity > Current_Count
    ) then signal sqlstate '45000' 
        set message_text = '房间已满';
    end if;
end //
DELIMITER ;

-- 插入住宿信息后更新Room和Student表
DELIMITER //
create trigger trg_ar2
after insert on Accommodation_Record
for each row
begin
	if new.State = '在住' then
	    update Room 
	    set Current_Count = Current_Count + 1
	    where new.Room_ID = Room_ID;
	   
		update Student 
	    set Room_ID = new.Room_ID
	    where Student_ID = new.Student_ID;
	end if;
end //
DELIMITER ;

-- 退宿后更新Room和Student表
DELIMITER //
create trigger trg_ar3
after update on Accommodation_Record
for each row
begin
	if old.State != '已退宿' and new.State = '已退宿' then
        update Room
        set Current_Count = Current_Count - 1
        where Room_ID = new.Room_ID;

        update Student
        set Room_ID = null
        where Student_ID = new.Student_ID;
    end if;
end //
DELIMITER ;

-- 更新缴费额度时更新缴费状态
DELIMITER //
create trigger trg_af1
before update on Accommodation_Fee
for each row
begin
    if new.Amount_Paid = new.Amount_Due then
        set new.State = '已缴清';
    elseif new.Amount_Paid > 0 and new.Amount_Paid < new.Amount_Due then
        set new.State = '部分缴纳';
    elseif new.Amount_Paid = 0 then
        set new.State = '未缴纳';
    end if;
end //
DELIMITER ;

-- 学生调换宿舍
DELIMITER //
create procedure sp_Swap_Room(
    in p_Student_ID INT,
    in p_New_Room_ID INT
)

begin
    declare v_Old_Room_ID INT;
    declare v_Old_Record_ID INT;

    start transaction;

    select Room_ID, Record_ID into v_Old_Room_ID, v_Old_Record_ID
    from Accommodation_Record
    where Student_ID = p_Student_ID and State = '在住'
    limit 1;

    if v_Old_Room_ID is null then
        signal sqlstate '45000' 
       	set message_text = '该学生当前未住宿，无法办理调换';
        rollback;
        
    elseif v_Old_Room_ID = p_New_Room_ID then
        signal sqlstate '45000' 
       	set message_text = '目标房间与当前房间相同，无需调换';
        rollback;
        
    else
        update Accommodation_Record 
        set State = '已退宿', Check_out_Date = CURRENT_DATE
        where Record_ID = v_Old_Record_ID;

        insert into Accommodation_Record (Student_ID, Room_ID, Check_in_Date, State)
        values (p_Student_ID, p_New_Room_ID, CURRENT_DATE, '在住');

        commit;
    end if;

end //
DELIMITER ;

-- 批量调价存储过程
DELIMITER //
create procedure sp_Adjust_Fee(
    in p_Building_ID   INT,
    in p_Rate          DECIMAL(5,4),
    in p_Academic_Year VARCHAR(20)
)
begin
    declare v_Affected INT default 0;

    select count(*) into v_Affected
    from Accommodation_Fee af
    join Student s  on af.Student_ID = s.Student_ID
    join Room r     on s.Room_ID = r.Room_ID
    join Building b on r.Building_ID = b.Building_ID
    where b.Building_ID = p_Building_ID
      and af.Academic_Year = p_Academic_Year
      and af.State != '已缴清';

    if v_Affected = 0 then
        signal sqlstate '45000'
        set message_text = '该楼栋指定学年没有可调价的未缴记录';
    end if;

    start transaction;

    update Accommodation_Fee af
    join Student s  on af.Student_ID = s.Student_ID
    join Room r     on s.Room_ID = r.Room_ID
    join Building b on r.Building_ID = b.Building_ID
    set af.Amount_Due = round(af.Amount_Due * (1 + p_Rate), 2)
    where b.Building_ID = p_Building_ID
      and af.Academic_Year = p_Academic_Year
      and af.State != '已缴清';

    commit;
end //
DELIMITER ;
