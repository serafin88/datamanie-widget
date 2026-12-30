from PyInstaller.utils.hooks import collect_all, collect_submodules
pd, pb, ph = collect_all('playwright')
# Preserve help/ relative to the bundled app module for open_help().
a = Analysis(['app.py'], binaries=pb, datas=pd + [('DatamanieWidget.ico', '.'), ('help/cs.html', 'help'), ('help/en.html', 'help')], hiddenimports=ph + collect_submodules('keyring.backends'), excludes=['PySide6.QtNetwork','PySide6.QtQuick','PySide6.QtQml','PySide6.QtPdf','PySide6.QtWebEngineCore','PySide6.QtWebEngineWidgets'])
# The widget uses Qt Widgets, not QML. Remove optional plugin families that pull in QML/PDF.
optional = ('virtualkeyboard','pdf','qml','quick')
def keep(entry):
    name = entry[0].replace('\\','/').lower()
    if name.rsplit('/', 1)[-1].startswith(('msvcp140', 'vcruntime140', 'concrt140', 'vccorlib140', 'vcomp140')) and name.endswith('.dll'):
        return False
    # Qt Widgets uses raster painting; the bundled software OpenGL renderer is unnecessary.
    if name == 'pyside6/opengl32sw.dll':
        return False
    # The widget uses Playwright, not Qt Network.
    if name.rsplit('/', 1)[-1] in (
        'qt6network.dll', 'qtnetwork.pyd',
        'qtuiotouchplugin.dll', 'qnetworklistmanager.dll',
        'qcertonlybackend.dll', 'qopensslbackend.dll',
        'qschannelbackend.dll'
    ):
        return False
    if name.rsplit('/', 1)[-1] in {'qgif.dll', 'qicns.dll', 'qjpeg.dll', 'qtga.dll', 'qtiff.dll', 'qwbmp.dll', 'qwebp.dll'}:
        return False
    if name.startswith('pyside6/'):
        parts = name.split('/')
        if 'plugins' in parts and any(any(x in part for x in optional) for part in parts[parts.index('plugins')+1:]):
            return False
        if '/translations/' in name and not name.endswith(('_cs.qm','_en.qm')):
            return False
        if parts[-1].startswith(('qt6qml','qt6quick','qt6pdf','qt6virtualkeyboard')):
            return False
    return True
a.binaries = [e for e in a.binaries if keep(e)]
a.datas = [e for e in a.datas if keep(e)]
pyz = PYZ(a.pure)
normal = EXE(pyz, a.scripts, [], exclude_binaries=True, name='DatamanieWidget', console=False, icon='DatamanieWidget.ico', upx=False)
debug = EXE(pyz, a.scripts, [], exclude_binaries=True, name='DatamanieWidgetDebug', console=True, icon='DatamanieWidget.ico', upx=False)
coll = COLLECT(normal, debug, a.binaries, a.datas, name='DatamanieWidget', upx=False)
