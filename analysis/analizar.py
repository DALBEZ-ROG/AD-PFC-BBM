from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
DATOS = RAIZ / "data"
GRAFICOS = RAIZ / "analysis" / "graficos"
TABLAS = RAIZ / "docs" / "ga-pe-u2" / "tablas"


def num(valor, decimales=2):
    return f"{valor:.{decimales}f}".replace(".", ",")


def media_y_de(serie, decimales=2):
    return f"{num(serie.mean(), decimales)} $\\pm$ {num(serie.std(ddof=1), decimales)}"


def guardar_tabla(nombre, encabezado, filas, formato):
    lineas = [f"\\begin{{tabular}}{{{formato}}}", "\\toprule", " & ".join(encabezado) + " \\\\", "\\midrule"]
    lineas += [" & ".join(f) + " \\\\" for f in filas]
    lineas += ["\\bottomrule", "\\end{tabular}", ""]
    (TABLAS / nombre).write_text("\n".join(lineas), encoding="utf-8")


def barras(ax, etiquetas, medias, desviaciones, titulo, unidad):
    ax.bar(etiquetas, medias, yerr=desviaciones, capsize=6, color=["#4C72B0", "#DD8452", "#55A868"][: len(etiquetas)])
    ax.set_title(titulo)
    ax.set_ylabel(unidad)
    for i, v in enumerate(medias):
        ax.annotate(num(v, 1), (i, v), ha="center", va="bottom", xytext=(0, 4), textcoords="offset points")


def b1():
    datos = pd.read_csv(DATOS / "b1_multietapa.csv")
    columnas = [("tamano_mb", "Tamaño (MB)"), ("construccion_sin_cache_s", "Construcción sin caché (s)"),
                ("construccion_con_cache_s", "Construcción con caché (s)"),
                ("arranque_hasta_healthy_s", "Arranque hasta healthy (s)")]
    grupos = datos.groupby("variante")
    orden = [v for v in ("una-etapa", "multietapa") if v in grupos.groups]
    filas = [[v] + [media_y_de(grupos.get_group(v)[c]) for c, _ in columnas] for v in orden]
    guardar_tabla("b1.tex", ["Variante"] + [t for _, t in columnas], filas, "lrrrr")
    figura, ejes = plt.subplots(1, 4, figsize=(15, 3.8))
    for ax, (c, t) in zip(ejes, columnas):
        barras(ax, orden, [grupos.get_group(v)[c].mean() for v in orden],
               [grupos.get_group(v)[c].std(ddof=1) for v in orden], t, "")
    figura.tight_layout()
    figura.savefig(GRAFICOS / "b1.png", dpi=200)
    plt.close(figura)


def b2():
    datos = pd.read_csv(DATOS / "b2_recuperacion.csv")
    respuestas = datos.groupby(["api_estado_http", "api_codigo"]).size().reset_index(name="veces")
    filas = [[str(r.api_estado_http), r.api_codigo.replace("_", "\\_"), str(r.veces)] for r in respuestas.itertuples()]
    guardar_tabla("b2-respuestas.tex", ["HTTP", "Código", "Veces"], filas, "rlr")
    columnas = [("api_latencia_s", "Respuesta del API con la base caída (s)"),
                ("segundos_hasta_unhealthy", "Hasta quedar unhealthy (s)"),
                ("segundos_api_vuelve", "Hasta que el API vuelve (s)"),
                ("segundos_reinicio_hasta_healthy", "Reinicio hasta healthy (s)")]
    filas = [[t, media_y_de(datos[c]), num(datos[c].min()), num(datos[c].max())] for c, t in columnas]
    guardar_tabla("b2-tiempos.tex", ["Medida", "Media $\\pm$ DE", "Mínimo", "Máximo"], filas, "lrrr")
    figura, ax = plt.subplots(figsize=(7, 3.8))
    ax.plot(datos["repeticion"], datos["segundos_reinicio_hasta_healthy"], marker="o", label="Reinicio hasta healthy")
    ax.plot(datos["repeticion"], datos["segundos_api_vuelve"], marker="s", label="API vuelve tras la base")
    ax.set_xlabel("Repetición")
    ax.set_ylabel("Segundos")
    ax.set_xticks(datos["repeticion"])
    ax.legend()
    ax.set_title("Recuperación ante fallos")
    figura.tight_layout()
    figura.savefig(GRAFICOS / "b2.png", dpi=200)
    plt.close(figura)


def b3():
    datos = pd.read_csv(DATOS / "b3_escalado.csv")
    columnas = [("latencia_media_ms", "Latencia media (ms)"), ("p95_ms", "Percentil 95 (ms)"),
                ("solicitudes_por_segundo", "Solicitudes por segundo"), ("errores_pct", "Errores (\\%)")]
    grupos = datos.groupby("replicas")
    orden = sorted(grupos.groups)
    filas = [[str(r)] + [media_y_de(grupos.get_group(r)[c]) for c, _ in columnas] for r in orden]
    guardar_tabla("b3.tex", ["Réplicas"] + [t for _, t in columnas], filas, "rrrrr")
    figura, ejes = plt.subplots(1, 3, figsize=(12, 3.8))
    for ax, (c, t) in zip(ejes, columnas[:3]):
        barras(ax, [f"{r} réplica" + ("s" if r > 1 else "") for r in orden],
               [grupos.get_group(r)[c].mean() for r in orden],
               [grupos.get_group(r)[c].std(ddof=1) for r in orden], t, "")
    figura.tight_layout()
    figura.savefig(GRAFICOS / "b3.png", dpi=200)
    plt.close(figura)


def main():
    GRAFICOS.mkdir(parents=True, exist_ok=True)
    TABLAS.mkdir(parents=True, exist_ok=True)
    for nombre, funcion in (("b1_multietapa.csv", b1), ("b2_recuperacion.csv", b2), ("b3_escalado.csv", b3)):
        if (DATOS / nombre).exists():
            funcion()
            print(f"Listo: {nombre}")
        else:
            print(f"Falta {nombre}: se omite")


if __name__ == "__main__":
    main()
