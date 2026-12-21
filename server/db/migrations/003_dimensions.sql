start transaction ;

-- 0. Защита: все элементы должны ссылаться на существующий тип оборудования
do $$
begin
    if exists (
        select 1 from elements e
        where e.element_type_id is null
           or not exists (select 1 from element_types t where t.id = e.element_type_id)
    ) then
        raise exception 'В elements есть объекты без корректного element_type_id. Сначала выполни: python fix_orphan_elements.py --delete (или --attach), затем повтори миграцию.';
    end if;
end $$ ;

-- 1. element_types: высотный габарит + дробные размеры (шаг сетки 0.5 м)
alter table element_types add column height numeric(6,2) not null default 0 ;

alter table element_types alter column length type numeric(6,2) using length::numeric(6,2) ;
alter table element_types alter column width type numeric(6,2) using width::numeric(6,2) ;
alter table element_types alter column zone_length type numeric(6,2) using zone_length::numeric(6,2) ;
alter table element_types alter column zone_width type numeric(6,2) using zone_width::numeric(6,2) ;

-- 2. elements: собственные габариты экземпляра (снимок из типа при создании)
alter table elements add column length numeric(6,2) ;
alter table elements add column width numeric(6,2) ;
alter table elements add column height numeric(6,2) not null default 0 ;

-- Backfill: переносим габариты существующих элементов из их типов
update elements e
set length = t.length,
    width  = t.width,
    height = t.height
from element_types t
where e.element_type_id = t.id ;

alter table elements alter column element_type_id set not null ;
alter table elements alter column length set not null ;
alter table elements alter column width set not null ;

-- 3. Дробные координаты элементов (иначе привязка к сетке 0.5 м теряется)
alter table elements alter column x type numeric(8,2) using x::numeric(8,2) ;
alter table elements alter column y type numeric(8,2) using y::numeric(8,2) ;

-- 4. Дробные размеры площадки
alter table projects alter column length type numeric(8,2) using length::numeric(8,2) ;
alter table projects alter column width type numeric(8,2) using width::numeric(8,2) ;

commit transaction ;