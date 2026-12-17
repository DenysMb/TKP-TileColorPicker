import configparser
import subprocess
import uuid
from utils import colorTupleToString, selectColor, setColorScheme, kwinrules, kcolorschemes, transformName, windowListToDictionary, getWindowList, reconfigureKWin

prefix = "TKP-"

subprocess.Popen(f'touch {kwinrules}'.split(), stdout=subprocess.PIPE)

createDirectoryCommand = f'mkdir -p {kcolorschemes}'
subprocess.Popen(createDirectoryCommand.split(), stdout=subprocess.PIPE)

windowList = getWindowList()
windowDictionary = windowListToDictionary(windowList)
windowNameList = [name for name in windowDictionary if name not in ('noApplication', 'No application')]

kdialogCommand = ['kdialog', '--title', 'TKP - Tile Color Picker', '--combobox', 'Select window to change title bar color', 'No application'] + windowNameList + ['--default', 'No application']

selectedWindow = subprocess.check_output(kdialogCommand, universal_newlines=True).strip()

noAppSelected = selectedWindow == 'No application'

if (noAppSelected):
    kdialogNoAppCommand = ['kdialog', '--title', 'TKP - Tile Color Picker', '--inputbox', 'Type application name']
    selectedWindowName = subprocess.check_output(kdialogNoAppCommand, universal_newlines=True).strip()
    selectedWindowClass = "(?i).*" + selectedWindowName + ".*"
else:
    selectedWindowClass = windowDictionary[selectedWindow]
    selectedWindowName = selectedWindow.strip()

appName = transformName(selectedWindowName)
ruleName = f'{prefix}{appName}'

hexColor, rgbTuple = selectColor()

rgbColor = colorTupleToString(rgbTuple)

newColorScheme = f'{kcolorschemes}/{ruleName}.colors'

colorScheme = setColorScheme(rgbTuple)

subprocess.Popen(f'cp {colorScheme} {newColorScheme}'.split(),
                 stdout=subprocess.PIPE).wait()

colorSchemeFile = open(newColorScheme, "r")
lines = colorSchemeFile.readlines()
colorSchemeFile.close()

newColorSchemeFile = open(newColorScheme, "w")

for line in lines:
    if "{BACKGROUND_1}" in line:
        line = line.replace("{BACKGROUND_1}", rgbColor)
    if "{BACKGROUND_2}" in line:
        line = line.replace("{BACKGROUND_2}", rgbColor)
    if "{BACKGROUND_3}" in line:
        line = line.replace("{BACKGROUND_3}", rgbColor)
    if "{BACKGROUND_4}" in line:
        line = line.replace("{BACKGROUND_4}", rgbColor)
    if "{BACKGROUND_5}" in line:
        line = line.replace("{BACKGROUND_5}", rgbColor)
    if "{BACKGROUND_6}" in line:
        line = line.replace("{BACKGROUND_6}", rgbColor)
    if "{HEADER_1}" in line:
        line = line.replace("{HEADER_1}", rgbColor)
    if "{HEADER_2}" in line:
        line = line.replace("{HEADER_2}", rgbColor)
    if "{NAME}" in line:
        line = line.replace("{NAME}", ruleName)
    newColorSchemeFile.write(line)

newColorSchemeFile.close()

kwinRulesConfig = configparser.ConfigParser(interpolation=None)
kwinRulesConfig.optionxform = str
kwinRulesConfig.read(kwinrules)

def findRuleGroup(name):
    for group in kwinRulesConfig.sections():
        if group == 'General' or group.startswith('$'):
            continue
        if kwinRulesConfig.get(group, 'Description', fallback='') == name:
            return group
    return None

ruleGroup = findRuleGroup(ruleName)
isAlreadyInKwinrules = ruleGroup is not None

def writeConfig(key, value, group):
    command = ['kwriteconfig6', '--file', kwinrules, '--group', str(group), '--key', key, value]
    subprocess.Popen(command, stdout=subprocess.PIPE).wait()

if not isAlreadyInKwinrules:
    # KWin does not renumber rule groups when rules are removed, so an index
    # computed from the rule count can collide with an existing group and
    # overwrite it; a UUID is always unique.
    ruleGroup = str(uuid.uuid4())

    wmClassComplete = "false" if noAppSelected else "true"
    wmClassMatch = "3" if noAppSelected else "1"

    writeConfig("Description", ruleName, ruleGroup)
    writeConfig("decocolor", ruleName, ruleGroup)
    writeConfig("decocolorrule", "2", ruleGroup)
    writeConfig("wmclass", selectedWindowClass, ruleGroup)
    writeConfig("wmclasscomplete", wmClassComplete, ruleGroup)
    writeConfig("wmclassmatch", wmClassMatch, ruleGroup)

    orderStr = kwinRulesConfig.get('General', 'Order', fallback='')
    rulesStr = kwinRulesConfig.get('General', 'rules', fallback='')

    if kwinRulesConfig.has_option('General', 'Order'):
        # KWin 6.8+ lists the rules in Order. A leftover non-empty rules key
        # makes KWin delete every group it does not list on the next load, so
        # merge it into Order and remove it.
        groups = [g for g in orderStr.split(',') if g]
        groups += [g for g in rulesStr.split(',') if g and g not in groups]
        groups.append(ruleGroup)

        writeConfig('Order', ','.join(groups), 'General')

        if rulesStr:
            deleteRules = ['kwriteconfig6', '--file', kwinrules, '--group', 'General', '--key', 'rules', '--delete']
            subprocess.Popen(deleteRules, stdout=subprocess.PIPE).wait()
    else:
        # KWin 6.7 and older read count and rules. List every existing group
        # so a KWin 6.8 migration treats this as a no-op instead of a purge.
        groups = [g for g in rulesStr.split(',') if g]
        groups += [g for g in kwinRulesConfig.sections()
                   if g != 'General' and not g.startswith('$') and g not in groups]
        groups.append(ruleGroup)

        writeConfig('count', str(len(groups)), 'General')
        writeConfig('rules', ','.join(groups), 'General')

    reconfigureKWin()
else:
    writeConfig("decocolor", "BreezeDark", ruleGroup)

    reconfigureKWin()

    subprocess.Popen('sleep 1'.split(), stdout=subprocess.PIPE).wait()

    writeConfig("decocolor", ruleName, ruleGroup)

    reconfigureKWin()
