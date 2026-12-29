; Instalador do Inventariar (Inno Setup 6).
; Antes: pyinstaller --noconsole --clean --noconfirm --name Inventariar --icon inventariar/icone.ico --add-data "inventariar/icone.ico;." inventariar/main.py
; itens.txt, config.txt e clientes NÃO vão no instalador: o app cria na 1ª execução, então
; reinstalar/atualizar/desinstalar nunca apaga os dados do usuário.

; versão lida de inventariar\versao.py (linha: VERSAO = "x.y.z"), fonte única
#define ArqVersao FileOpen(AddBackslash(SourcePath) + "..\inventariar\versao.py")
#define LinhaVersao FileRead(ArqVersao)
#expr FileClose(ArqVersao)
#define AppVersao Copy(LinhaVersao, Pos('"', LinhaVersao) + 1, RPos('"', LinhaVersao) - Pos('"', LinhaVersao) - 1)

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
SetupIconFile=..\inventariar\icone.ico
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
Source: "..\dist\Inventariar\*"; Excludes: "itens.txt,config.txt,clientes,orcamentos"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\Inventariar"; Filename: "{app}\Inventariar.exe"
Name: "{autodesktop}\Inventariar"; Filename: "{app}\Inventariar.exe"; Tasks: desktopicon

[Run]
; sem skipifsilent: na atualização automática (/SILENT) o app reabre sozinho
Filename: "{app}\Inventariar.exe"; Description: "{cm:LaunchProgram,Inventariar}"; Flags: nowait postinstall
