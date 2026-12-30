import unicodedata
import subprocess
import colorsys
import os
import shutil
import sys

dir = os.path.dirname(__file__)
darkColorScheme = f"{dir}/TemplateDark.colors"
lightColorScheme = f"{dir}/TemplateLight.colors"
kwinrules = os.path.expanduser("~/.config/kwinrulesrc")
kcolorschemes = os.path.expanduser("~/.local/share/color-schemes")


def colorTupleToString(color):
    colorString = f'{",".join(map(str, tuple(map(int, color))))}'

    print(f'Color tuple: {colorString}')

    return colorString


def setColorScheme(color):
    r = color[0]
    g = color[1]
    b = color[2]

    if (r*0.299 + g*0.587 + b*0.114) > 186:
        return lightColorScheme
    else:
        return darkColorScheme


qdbusCandidates = ('qdbus6', 'qdbus-qt6', 'qdbus')


def reconfigureKWin():
    qdbus = next((c for c in qdbusCandidates if shutil.which(c)), None)

    if not qdbus:
        print('qdbus not found: install qt6-tools or qt5-tools', file=sys.stderr)
        return

    subprocess.run([qdbus, 'org.kde.KWin', '/KWin', 'reconfigure'])


def kcolorchooserCommand():
    if shutil.which('kcolorchooser'):
        return ['kcolorchooser', '--print']

    if shutil.which('flatpak'):
        flatpakApps = subprocess.run(
            ['flatpak', 'list', '--app'], capture_output=True,
            universal_newlines=True
        ).stdout

        if 'org.kde.kcolorchooser' in flatpakApps:
            return ['flatpak', 'run', '--command=kcolorchooser', 'org.kde.kcolorchooser', '--print']

    print('kcolorchooser not found: install the package or the org.kde.kcolorchooser flatpak', file=sys.stderr)
    sys.exit(1)


def selectColor():
    print("Select window color from screen")

    hexColor = subprocess.check_output(
        kcolorchooserCommand(), universal_newlines=True).strip()

    print(f'Window color: {hexColor}')

    rgbTuple = tuple(int(hexColor[i:i+2], 16) for i in range(1, 7, 2))

    print(f'RGB color: {rgbTuple}')
    print(f'Hex color: {hexColor}')

    return hexColor, rgbTuple

def appDisplayName(appId):
    if not appId:
        return ''

    name = appId.rsplit('.', 1)[-1]

    return name if name[0].isupper() else name.capitalize()


def registerApp(appId, windowList):
    displayName = appDisplayName(appId)

    if not displayName or 'plasmashell' in displayName.lower():
        return

    if displayName not in windowAppNames:
        windowAppNames[displayName] = appId
        windowList.append(displayName)


def getWindowList():
    windowAppNames.clear()
    windowList = []

    try:
        import dbus
    except ImportError:
        return windowList

    try:
        bus = dbus.SessionBus()
        runner = bus.get_object('org.kde.KWin', '/WindowsRunner')
        matches = dbus.Interface(runner, 'org.kde.krunner1').Match('')
    except dbus.exceptions.DBusException:
        return windowList

    seen = set()

    for match in matches:
        matchId = str(match[0])

        if not matchId.startswith('0_') or matchId in seen:
            continue

        seen.add(matchId)
        appId = str(match[2])

        if not appId:
            try:
                uuid = matchId.split('{')[1].rstrip('}')
                info = dbus.Interface(
                    bus.get_object('org.kde.KWin', '/KWin'),
                    'org.kde.KWin'
                ).getWindowInfo(uuid)
                appId = str(info.get('resourceClass') or info.get('resourceName') or '')
            except (dbus.exceptions.DBusException, IndexError):
                appId = ''

        registerApp(appId, windowList)

    return windowList


def transformName(name):
    name = unicodedata.normalize('NFD', name)
    # the name becomes part of the color scheme file name; keep it a single
    # token so spaces cannot break file operations or decoration lookups
    return name.upper().replace(' ', '_')

windowAppNames = {}


def windowListToDictionary(list):
    windowDictionary = {
        'noApplication': 'No application',
    }

    for windowName in list:
        windowName = windowName.strip()

        if windowName:
            windowDictionary[windowName] = windowAppNames.get(windowName, '')

    return windowDictionary
