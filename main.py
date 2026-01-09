from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from typing import List
import json

app = FastAPI(title="API Ventas", version="1.0")


# ---------- Modelos (Pydantic) ----------
class ProductoIn(BaseModel):
    nombre: str = Field(min_length=1, max_length=60)
    precio: float = Field(gt=0)      # > 0
    cantidad: int = Field(gt=0)      # > 0


class ProductoOut(ProductoIn):
    pass


# ---------- "Base de datos" en memoria ----------
# (más adelante lo migramos a SQLite o Mongo)
productos: List[ProductoOut] = []


# ---------- Endpoints ----------
@app.get("/")
def root():
    return {"status": "ok", "message": "API Ventas funcionando"}


@app.get("/productos", response_model=List[ProductoOut])
def listar_productos():
    return productos


@app.post("/productos", response_model=ProductoOut, status_code=201)
def agregar_producto(p: ProductoIn):
    nombre_in = p.nombre.strip().lower()

    for i, existente in enumerate(productos):
        if existente.nombre.strip().lower() == nombre_in:
            # Si el mismo nombre trae otro precio, es inconsistente
            if existente.precio != p.precio:
                raise HTTPException(
                    status_code=400,
                    detail=f"El producto '{p.nombre}' ya existe con otro precio ({existente.precio})."
                )

            # Mismo nombre y mismo precio: sumamos cantidad
            productos[i].cantidad += p.cantidad
            return productos[i]

    # No existe: lo agregamos nuevo
    prod = ProductoOut(**p.model_dump())
    productos.append(prod)
    return prod



@app.delete("/productos/{indice}")
def eliminar_producto(indice: int):
    if indice < 0 or indice >= len(productos):
        raise HTTPException(status_code=404, detail="Índice inválido")
    eliminado = productos.pop(indice)
    return {"ok": True, "eliminado": eliminado}


@app.get("/total")
def total():
    total_venta = sum(p.precio * p.cantidad for p in productos)
    return {"total": total_venta}


@app.post("/guardar")
def guardar(archivo: str = "venta.json"):
    data = [p.model_dump() for p in productos]
    with open(archivo, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)
    return {"ok": True, "archivo": archivo, "cantidad_productos": len(productos)}


@app.post("/cargar")
def cargar(archivo: str = "venta.json"):
    try:
        with open(archivo, "r", encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="No existe el archivo de venta")

    # Validar que lo cargado cumple el esquema
    try:
        cargados = [ProductoOut(**item) for item in data]
    except Exception:
        raise HTTPException(status_code=400, detail="El JSON no tiene el formato esperado")

    productos.clear()
    productos.extend(cargados)
    return {"ok": True, "archivo": archivo, "cantidad_productos": len(productos)}
