; 脚本由 Inno Setup 脚本向导生成。
; 请确保您已经运行了 "打包发布.bat" 并在 dist 目录下生成了文件夹。

#define MyAppName "科艺社团智能评审系统"
#define MyAppVersion "1.0"
#define MyAppPublisher "科艺评审组"
#define MyAppExeName "智能评审系统.exe"

[Setup]
; NOTE: The value of AppId uniquely identifies this application. Do not use the same AppId value in installers for other applications.
; (To generate a new GUID, click Tools | Generate GUID inside the IDE.)
AppId={{A1B2C3D4-E5F6-7890-1234-567890ABCDEF}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\{#MyAppName}
DisableProgramGroupPage=yes
; 生成的安装包放在哪里
OutputDir=installer_output
; 安装包的名字
OutputBaseFilename=ReviewSystem_Setup_v1.0
; 压缩算法
Compression=lzma
SolidCompression=yes
WizardStyle=modern

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
; 这里指向您 dist 目录下的文件，请确保路径正确
Source: "dist\智能评审系统\{#MyAppExeName}"; DestDir: "{app}"; Flags: ignoreversion
Source: "dist\智能评审系统\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
; 注意: 不要忘了包含 .env 和 评分标准
; Source: "dist\智能评审系统\.env"; DestDir: "{app}"; Flags: ignoreversion
; Source: "dist\智能评审系统\01评分标准.txt"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent
