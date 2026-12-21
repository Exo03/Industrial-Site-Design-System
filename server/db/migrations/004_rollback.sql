start transaction ;
drop index if exists idx_project_members_user ;
alter table project_members drop constraint if exists chk_role ;
alter table project_members drop column role ;
commit transaction ;