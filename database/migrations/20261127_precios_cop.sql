-- Ejecutar una sola vez en una base existente para actualizar el menú de demostración.
BEGIN;

UPDATE productos AS producto
SET precio = precios.precio
FROM (VALUES
    ('Hamburguesa Clásica', 20000.00),
    ('Hamburguesa BBQ', 20000.00),
    ('Hamburguesa Pollo', 20000.00),
    ('Coca-Cola 500ml', 4000.00),
    ('Jugo de naranja', 6000.00),
    ('Agua mineral', 3000.00),
    ('Papas fritas medianas', 8000.00),
    ('Papas fritas grandes', 12000.00),
    ('Helado de vainilla', 7000.00)
) AS precios(nombre, precio)
WHERE producto.nombre = precios.nombre;

COMMIT;
