#define MyAppName "河岸风云"
#define MyAppVersion "1.0.1"
#define MyAppPublisher "Pax RiverChess"
#define MyAppURL "https://github.com/puangxiao/RiverChess"
#define MyAppExeName "RiverChess.exe"

[Setup]
AppId={{8E4F2A61-5C3D-4B7E-A9F1-6D2C8B4E7A35}}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}
AppUpdatesURL={#MyAppURL}
VersionInfoVersion=1.0.1.0
VersionInfoCompany={#MyAppPublisher}
VersionInfoDescription=河岸风云 · 军旗 — 简约风棋类桌游
VersionInfoProductName={#MyAppName}
VersionInfoProductVersion={#MyAppVersion}
VersionInfoCopyright=Pax RiverChess · 河岸风云 · 2026
DefaultDirName={autopf}\RiverChess
DefaultGroupName=河岸风云
DisableProgramGroupPage=auto
PrivilegesRequired=admin
PrivilegesRequiredOverridesAllowed=dialog
AllowNoIcons=yes
OutputDir=..\发布
OutputBaseFilename=RiverChess_Setup_v{#MyAppVersion}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
LicenseFile=..\许可协议.txt
CloseApplications=yes
RestartApplications=no
UninstallDisplayIcon={app}\{#MyAppExeName}
UninstallDisplayName={#MyAppName}

[Languages]
; ChineseSimplified.isl 取自 Inno Setup 官方仓库 Files/Languages/ChineseSimplified.isl
; 随脚本一起提供，避免官方 Inno Setup 未自带简体中文语言文件时编译失败
Name: "chinesesimplified"; MessagesFile: "ChineseSimplified.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[CustomMessages]
chinesesimplified.StartMenuIcon=创建开始菜单快捷方式(&S)
english.StartMenuIcon=Create a Start Menu shortcut

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: checkedonce
Name: "startmenuicon"; Description: "{cm:StartMenuIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: checkedonce

[Files]
Source: "..\发布\dist\RiverChess\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\规则表.md"; DestDir: "{app}\docs"; Flags: ignoreversion
Source: "..\README.md"; DestDir: "{app}\docs"; Flags: ignoreversion
Source: "..\棋盘_标准版.png"; DestDir: "{app}\docs"; Flags: ignoreversion

[Icons]
Name: "{group}\河岸风云"; Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"; Tasks: startmenuicon
Name: "{autodesktop}\河岸风云"; Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,河岸风云}"; Flags: nowait postinstall skipifsilent unchecked
