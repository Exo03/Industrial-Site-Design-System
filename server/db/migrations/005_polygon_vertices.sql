start transaction ;

-- Вершины полигона в метрах (JSON-массив [[x, y], ...]); NULL = прямоугольник
alter table elements add column vertices jsonb ;

commit transaction ;