start transaction ;

-- Добавляем колонку роли в таблицу участников проекта.
-- Владелец проекта всегда действует как admin (проверка в коде);
-- для остальных участников role ∈ {admin, engineer, viewer}.
alter table project_members
    add column role varchar(16) not null default 'viewer';

alter table project_members add constraint chk_role
    check (role in ('admin', 'engineer', 'viewer'));

-- Индекс для быстрого поиска проектов, где пользователь участник (для user_projects).
create index idx_project_members_user on project_members(user_id);

commit transaction ;