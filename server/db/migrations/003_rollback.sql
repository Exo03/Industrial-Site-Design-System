start transaction ;

alter table elements alter column element_type_id drop not null ;

alter table projects alter column length type int using round(length)::int ;
alter table projects alter column width type int using round(width)::int ;

alter table elements alter column x type int using round(x)::int ;
alter table elements alter column y type int using round(y)::int ;

alter table elements drop column height ;
alter table elements drop column width ;
alter table elements drop column length ;

alter table element_types alter column zone_width type int using round(zone_width)::int ;
alter table element_types alter column zone_length type int using round(zone_length)::int ;
alter table element_types alter column width type int using round(width)::int ;
alter table element_types alter column length type int using round(length)::int ;

alter table element_types drop column height ;

commit transaction ;