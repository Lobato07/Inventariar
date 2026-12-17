; Instalador do Inventariar (Inno Setup 6).
; Antes: pyinstaller --noconsole --clean --noconfirm --name Inventariar inventariar/main.py
; itens.txt e config.txt NÃO vão no instalador: o app cria na 1ª execução, então
; reinstalar/atualizar/desinstalar nunca apaga os dados do usuário.

#define AppVersao "1.0.0"

[Setup]
AppId={{8F3B2C1A-6D4E-4B7F-9A2E-1C5D7E9F0A3B}
AppName=Inventariar
AppVersion={#AppVersao}
DefaultDirName={userdocs}\Inventariar
DefaultGroupName=Inventariar
; sem administrador: o app precisa gravar na própria pasta
PrivilegesRequired=lowest
DisableDirPage=no
DisableProgramGroupPage=yes
UninstallDisplayIcon={app}\Inventariar.exe
OutputDir=Output
OutputBaseFilename=Inventariar-Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern

[Languages]
Name: "ptbr"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
; Excludes: dados criados ao testar o .exe em dist\ não podem entrar no pacote
Source: "..\dist\Inventariar\*"; Excludes: "itens.txt,config.txt,orcamentos"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\Inventariar"; Filename: "{app}\Inventariar.exe"
Name: "{autodesktop}\Inventariar"; Filename: "{app}\Inventariar.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\Inventariar.exe"; Description: "{cm:LaunchProgram,Inventariar}"; Flags: nowait postinstall skipifsilent
