CREATE TABLE IF NOT EXISTS productos (
    codigo TEXT PRIMARY KEY NOT NULL,
    nombre TEXT NOT NULL,
    categoria TEXT NOT NULL,
    stock_inicial INTEGER NOT NULL CHECK (stock_inicial >= 0),
    stock_actual INTEGER NOT NULL CHECK (stock_actual >= 0),
    meses_cobertura REAL NOT NULL CHECK (meses_cobertura > 0)
);

CREATE TABLE IF NOT EXISTS movimientos (
    id INTEGER PRIMARY KEY,
    codigo_producto TEXT NOT NULL REFERENCES productos(codigo),
    tipo TEXT NOT NULL CHECK (tipo IN ('entrada', 'salida')),
    cantidad INTEGER NOT NULL CHECK (cantidad > 0),
    motivo TEXT NOT NULL,
    fecha TEXT NOT NULL,
    hora TEXT NOT NULL DEFAULT '',
    nota TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS pedidos (
    numero INTEGER PRIMARY KEY,
    codigo_producto TEXT NOT NULL REFERENCES productos(codigo),
    cantidad_total INTEGER NOT NULL CHECK (cantidad_total > 0),
    cantidad_pendiente INTEGER NOT NULL CHECK (cantidad_pendiente BETWEEN 0 AND cantidad_total),
    proveedor TEXT NOT NULL DEFAULT '',
    llegada TEXT
);

CREATE INDEX IF NOT EXISTS movimientos_fecha ON movimientos(fecha);
CREATE INDEX IF NOT EXISTS movimientos_producto ON movimientos(codigo_producto);
CREATE INDEX IF NOT EXISTS pedidos_producto ON pedidos(codigo_producto);
