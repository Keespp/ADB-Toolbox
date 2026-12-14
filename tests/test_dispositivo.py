from comun import Resultado, crear_app, poner_adb, esperar, T

PROPS_POS = """[ro.product.model]: [NEW9310]
[ro.product.manufacturer]: [NEWPOS]
[ro.product.cpu.abi]: [armeabi-v7a]
[ro.build.version.release]: [10]
[ro.build.version.sdk]: [29]
[ro.build.display.id]: [sl8541e_Natv-userdebug 10 QP1A.190711.020 test-keys]
[ro.imagename]: [new9220-pro-normal-dev-10.00.33-fw.img]
[ro.serialno]: [15300000000042]
[persist.sys.serialno]: [9310000042]
[persist.sys.cid]: [0]
"""

BATERIA = """  present: true
  level: 72
  status: 2
  health: 2
  temperature: 312
"""

APPS = """PKG:com.keesp.signage
    versionCode=1 minSdk=21 targetSdk=34
    versionName=1.0.0
PKG:com.app.sinversion
    versionCode=7 minSdk=21 targetSdk=29
"""

PS_TOYBOX = """USER           PID  PPID     VSZ    RSS WCHAN            ADDR S NAME
root             1     0   12345   3000 0                   0 S init
root           500     1   20000   8000 0                   0 S adbd
shell          600   500   10000   1500 0                   0 S sh
shell          700   600  900000  60000 0                   0 S app_process
shell          800   500   10000   1400 0                   0 S sh
shell          801   800   10000   2000 0                   0 R ps
system         900     1 1500000 200000 0                   0 S system_server
"""

PS_TOOLBOX = """USER     PID   PPID  VSIZE  RSS     WCHAN    PC        NAME
root      1     0     8904   788   ffffffff 00000000 S /init
root      250   1     10560  700   ffffffff 00000000 S /sbin/adbd
shell     950   250   9148   1200  ffffffff 00000000 S logcat
shell     900   250   9148   300   ffffffff 00000000 S /system/bin/sh
shell     901   900   9148   900   00000000 b6f0c2d4 R ps
"""

def stat(pid, nombre, padre, cpu):
    return "%d (%s) S %d 0 0 0 -1 0 0 0 0 0 %d 0 0 0 20 0 1 0" % (pid, nombre, padre, cpu)

MUESTRAS_CPU = "\n".join([
    "800",
    "cpu  3000 0 1000 4000 0 0 0 0 0 0",
    "cpu0 750 0 250 1000 0 0 0 0 0 0",
    "intr 12345 0 0 0",
    stat(1, "init", 0, 100),
    stat(500, "adbd", 1, 50),
    stat(700, "app_process", 500, 200),
    stat(710, "scrcpy (x) y", 700, 0),
    stat(800, "sh", 500, 5),
    stat(801, "cat", 800, 1),
    stat(900, "system_server", 1, 1000),
    "cat: /proc/999/stat: No such file or directory",
    "---",
    "cpu  3500 0 1200 4300 0 0 0 0 0 0",
    "cpu0 875 0 300 1075 0 0 0 0 0 0",
    "cpu1 875 0 300 1075 0 0 0 0 0 0",
    "cpu2 875 0 300 1075 0 0 0 0 0 0",
    "cpu3 875 0 300 1075 0 0 0 0 0 0",
    stat(1, "init", 0, 120),
    stat(500, "adbd", 1, 60),
    stat(700, "app_process", 500, 280),
    stat(710, "scrcpy (x) y", 700, 10),
    stat(800, "sh", 500, 25),
    stat(803, "cat", 800, 2),
    stat(950, "sh", 500, 40),
    stat(900, "system_server", 1, 1300),
]) + "\n"

ZONAS = """cpu-0-0-usr 45200
cpu-1-0-usr 51900
gpuss-0-usr 48000
ddr_thermal 421
xo-therm 38000
axp2202-battery 31000
pm8150b_tz -273000
62000
"""

def responder(args):
    if args == ["exec-out", "getprop"]:
        return 0, PROPS_POS, ""
    if args == ["exec-out", "ps", "-A"]:
        return 0, PS_TOYBOX, ""
    if args[:3] == ["exec-out", "dumpsys", "battery"]:
        return 0, BATERIA, ""
    if args[:2] == ["exec-out", "wm"]:
        return 0, ("Physical size: 720x1600\n" if args[2] == "size"
                   else "Physical density: 320\n"), ""
    if args[:2] == ["exec-out", "cat"] and "meminfo" in args[2]:
        return 0, "MemTotal:         968264 kB\nMemAvailable:     314572 kB\n", ""
    if args[:2] == ["exec-out", "ip"]:
        return (0, "    inet 192.168.1.50/24\n", "") if args[-1] == "wlan0" else (0, "", "")
    if args[:2] == ["exec-out", "sh"]:
        orden = args[3]
        if "df -h /data" in orden:
            return 0, "/dev/block/mmcblk0p42 4.9G 1.4G 3.4G 30% /data\n", ""
        if "/proc/uptime" in orden:
            return 0, "3725.4 100.0\n", ""
        if "pm list packages" in orden:
            return 0, APPS, ""
        if "/proc/stat" in orden:
            return 0, MUESTRAS_CPU, ""
        if "thermal_zone" in orden:
            return 0, ZONAS, ""
    return None

def correr():
    r = Resultado("Datos del dispositivo")
    app = crear_app(serial="15300000000042")
    adb = poner_adb(app, responder)

    app._info_worker()
    esperar(app)
    v = {c: e.get() for c, e in app.info_labels.items()}

    serie = app.info_labels["Serie"]
    r.check(serie.cget("state") == "readonly",
            "los valores son campos de sólo lectura, no etiquetas")
    serie._entry.insert(0, "zz")
    r.check(serie.get() == v["Serie"], "y no se pueden editar por descuido")
    serie._entry.selection_range(0, "end")
    r.check(serie._entry.selection_get() == v["Serie"],
            "el ratón selecciona el valor entero, listo para Ctrl+C")

    largo = "p291-userdebug 9 PPR1.180610.011 eng.compilador.20240101.120000"
    app._info_set("Compilación", largo)
    esperar(app, 100)
    r.check(app.info_labels["Compilación"].get() == largo,
            "un valor largo no se recorta: lo que se copia es el valor completo")
    app._info_set("Compilación", v["Compilación"])
    esperar(app, 100)

    portapapeles = []
    app.clipboard_clear = lambda: portapapeles.clear()
    app.clipboard_append = portapapeles.append
    app._info_copiar()
    copiado = "".join(portapapeles)
    r.check("Dispositivo\n" in copiado and "  Serie: 9310000042" in copiado
            and "  CID: 0" in copiado,
            "«Copiar» lleva toda la ficha, por tarjetas y campo a campo")

    r.check(v["Serie"] == "9310000042",
            "el serial es el de la etiqueta (persist.sys.serialno), no el del USB")
    r.check(v["CID"] == "0", "un CID de valor 0 se muestra: no es lo mismo que vacío")
    r.check(v["Compilación"] == "10.00.33",
            "el número de compilación sale de ro.imagename, no de display.id")
    r.check(v["SDK"] == "29   (Android 10)", "el SDK se traduce a versión de Android")
    r.check(v["Nivel"] == "72 %" and v["Estado"] == "cargando",
            "la batería se traduce a texto (status=2 -> cargando)")
    r.check(v["Temperatura"] == "31.2 °C", "la temperatura va en grados, no en décimas")
    r.check(v["/data"] == "3.4G libres de 4.9G   (30% usado)", "almacenamiento")
    r.check(v["RAM"] == "0.3 GB libres de 0.9 GB", "memoria")
    r.check(v["Encendido hace"] == "1h 2m 5s", "el uptime se lee en claro")
    r.check(v["Ethernet"] == "no conectado", "una interfaz sin IP lo dice")
    r.check(app.info_bars["/data"].get() == 0.30,
            "la barra de ocupación refleja el porcentaje real")
    r.check(app.info_bars["/data"].cget("progress_color") == T.COLOR_GREEN,
            "y al 30% se pinta en verde")
    r.check(sum(1 for c, _ in adb.comandos if c == ["exec-out", "getprop"]) == 1,
            "las propiedades se piden de una vez, no una por campo")
    r.check(all(c[0] == "exec-out" for c, _ in adb.comandos),
            "el panel sólo lee, no escribe nada en el equipo")

    r.check(T.ram_de_adb(PS_TOYBOX) == 8000 + 1500 + 60000,
            "la RAM de adb suma adbd y todo lo que cuelga de él (scrcpy incluido), "
            "sin nuestro propio ps ni el sh que lo lanza")
    r.check(T.ram_de_adb(PS_TOOLBOX) == 700 + 1200,
            "y entiende el ps antiguo de Android 7 (columna de estado sin título)")
    r.check(T.ram_de_adb("") is None and T.ram_de_adb("no es ps\n1 2 3") is None
            and T.ram_de_adb(PS_TOYBOX.replace("adbd", "otro")) is None,
            "sin adbd a la vista no se inventa una cifra")
    r.check(v["RAM de adb"] == "68 MB   (7.2 % de la RAM)",
            "la RAM de adb se da en MB y en porcentaje: " + v["RAM de adb"])
    tramo = app.info_partes["RAM"]
    sitio = tramo.place_info()
    r.check(tramo.winfo_manager() == "place"
            and abs(float(sitio["relx"]) - (1 - 314572 / 968264.0)) < 1e-3
            and abs(float(sitio["relwidth"]) - 69500 / 968264.0) < 1e-3,
            "la parte de adb va en azul al final de lo usado de la barra de RAM")
    r.check(tramo.cget("fg_color") == T.COLOR_ACCENT,
            "y en el mismo azul que el rótulo «RAM de adb», que hace de leyenda")

    r.check(v["Arquitectura"] == "armeabi-v7a",
            "la ABI sale como «Arquitectura»: «CPU» es ahora el uso del procesador")
    uso, adb_cpu, nucleos = T.cpu_de_muestras(MUESTRAS_CPU)
    r.check(abs(uso - 0.70) < 1e-9 and nucleos == 4,
            "el uso de CPU es lo que no fue reposo (idle + iowait) entre las dos "
            "muestras de /proc/stat, contando todos los núcleos")
    r.check(abs(adb_cpu - 0.10) < 1e-9,
            "la CPU de adb suma adbd y lo que cuelga de él (scrcpy incluido), sin "
            "el sh que toma la muestra ni lo que nació entre medias: %r" % adb_cpu)
    r.check(T.cpu_de_muestras("") is None
            and T.cpu_de_muestras(MUESTRAS_CPU.replace("---", "--")) is None
            and T.cpu_de_muestras(MUESTRAS_CPU.replace("cpu  ", "xpu  ")) is None,
            "sin las dos muestras de /proc/stat no se inventa una cifra")
    r.check(T.cpu_de_muestras(MUESTRAS_CPU.replace("adbd", "otro"))[1] is None,
            "sin adbd a la vista la CPU total sale igual, pero la de adb no")
    r.check(v["CPU"] == "70 % en uso   (4 núcleos)", "uso de CPU: " + v["CPU"])
    r.check(v["CPU de adb"] == "10.0 % de la CPU", "CPU de adb: " + v["CPU de adb"])
    tramo_cpu = app.info_partes["CPU"]
    sitio = tramo_cpu.place_info()
    r.check(abs(app.info_bars["CPU"].get() - 0.70) < 1e-3
            and tramo_cpu.winfo_manager() == "place"
            and abs(float(sitio["relwidth"]) - 0.10) < 1e-3,
            "la barra de CPU lleva, como la de RAM, la parte de adb en azul")
    orden_cpu = next(c[3] for c, _ in adb.comandos if "/proc/stat" in " ".join(c))
    r.check('"' not in orden_cpu and "'" not in orden_cpu and "sleep 1" in orden_cpu,
            "las dos muestras van en una sola orden sin comillas, a un segundo")

    r.check(v["Temperaturas"] == "CPU 51.9 °C   GPU 48.0 °C   RAM 42.1 °C",
            "temperaturas por tipo, la más alta de cada uno, en grados aunque "
            "lleguen en milésimas o décimas: " + v["Temperaturas"])
    r.check(T.temperaturas("soc-thermal 52000\n") == "CPU 52.0 °C",
            "la zona soc-thermal de las RK322x cuenta como CPU")
    r.check(T.temperaturas("board-therm 40000\nquiet-therm 45500\n")
            == "45.5 °C   (quiet-therm)",
            "si ninguna zona es de CPU, GPU o RAM, sale la más caliente con su nombre")
    r.check(T.temperaturas("axp2202-battery 35200\nmtktsbattery 30000\n") == "",
            "la batería no se repite aquí: ya tiene su tarjeta")
    r.check(T.temperaturas("") == "" and T.temperaturas("cpu_thermal -40\n") == ""
            and T.temperaturas("cpu_thermal 127000\n") == "",
            "lecturas imposibles (bajo cero, 127 °C de sensor suelto) se descartan")

    poner_adb(app, lambda a: (0, PS_TOOLBOX.splitlines()[0] + "\n", "")
              if a == ["exec-out", "ps", "-A"] else
              (0, PS_TOOLBOX, "") if a == ["exec-out", "ps"] else responder(a))
    app._info_worker()
    esperar(app)
    r.check(app.info_labels["RAM de adb"].get().startswith("1.9 MB"),
            "si ps -A no lista nada (toolbox), se repite con ps a secas")

    poner_adb(app, lambda a: (0, "", "") if a[:2] == ["exec-out", "ps"]
              else responder(a))
    app._info_worker()
    esperar(app)
    r.check(app.info_labels["RAM de adb"].get() == "no disponible"
            and not tramo.winfo_manager(),
            "si no se puede medir, lo dice y la barra queda de un solo color")

    adb = poner_adb(app, responder)
    app._info_vaciar()
    app._info_carga = 7
    app._info_worker(ficha=6)
    esperar(app, 150)
    r.check(app.info_labels["Modelo"].get() == "—",
            "lo que llega de una carga anterior (de otro equipo) se descarta")
    r.check(not adb.se_mando("dumpsys battery"),
            "y esa carga deja de preguntar al equipo en cuanto queda vieja")
    app._info_worker(ficha=7)
    esperar(app, 150)

    for pct, color, nombre in ((0.50, T.COLOR_GREEN, "verde"),
                               (0.75, T.COLOR_AMBER, "ámbar"),
                               (0.95, T.COLOR_RED, "rojo")):
        app._info_bar("RAM", pct)
        esperar(app, 120)
        r.check(app.info_bars["RAM"].cget("progress_color") == color,
                "al %d%% la barra sale %s" % (pct * 100, nombre))
    app._info_bar("RAM", 5.0)
    esperar(app, 120)
    r.check(app.info_bars["RAM"].get() == 1.0, "un valor imposible se recorta")

    adb.limpiar()
    del app.salida[:]
    tabla = {}
    app.ventana_tabla = lambda titulo, cols, filas, anchos=None: tabla.update(
        {"titulo": titulo, "columnas": cols, "filas": filas})
    app.action_list_packages()
    esperar(app, 200)
    orden = adb.comandos[0][0][3]
    r.check(len(adb.comandos) == 1, "todas las versiones en una sola llamada a adb")
    r.check('"' not in orden and "'" not in orden,
            "la orden va sin comillas: así llega intacta desde Windows")
    r.check(tabla.get("columnas") == ["Paquete", "Versión", "Código"],
            "el listado sale en tabla ordenable, no volcado a la consola")
    r.check(("com.keesp.signage", "1.0.0", "1") in tabla.get("filas", []),
            "cada app sale con versionName y versionCode")
    r.check(("com.app.sinversion", "?", "7") in tabla.get("filas", []),
            "una app sin versionName no rompe el listado")

    app.destroy()
    return r.resumen()

if __name__ == "__main__":
    import sys
    sys.exit(1 if correr() else 0)
