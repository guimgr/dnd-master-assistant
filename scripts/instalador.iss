; Instalador do Windows. Rode scripts\empacotar.py antes e passe a versao: ISCC /DVersao=0.1.0
#ifndef Versao
  #error Informe a versao com /DVersao
#endif
#define Nome "D&D Master Assistant"
#define Origem "..\dist\DnD Master Assistant"

[Setup]
AppId={{6E0B7D0C-3B0E-4B8D-9E57-2C1F5D5E5A21}
AppName={#Nome}
AppVersion={#Versao}
AppPublisher=D&D Master Assistant
DefaultDirName={autopf}\DnD Master Assistant
DisableProgramGroupPage=yes
; Instala so para a pessoa, sem pedir senha de administrador.
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=..\dist
OutputBaseFilename=DnD-Master-Assistant-{#Versao}-instalador
Compression=lzma2
SolidCompression=yes
WizardStyle=modern

[Languages]
Name: "pt"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"

[Tasks]
Name: "mesa"; Description: "Criar um atalho na area de trabalho"

; So as pastas do programa. Os dados ficam em outro lugar e nunca sao tocados.
[InstallDelete]
Type: filesandordirs; Name: "{app}\backend"
Type: filesandordirs; Name: "{app}\frontend"
Type: filesandordirs; Name: "{app}\runtime"

[Files]
Source: "{#Origem}\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion

[Icons]
Name: "{autoprograms}\{#Nome}\{#Nome}"; Filename: "{app}\iniciar.bat"
Name: "{autoprograms}\{#Nome}\Importar livros"; Filename: "{app}\importar_livros.bat"
Name: "{autoprograms}\{#Nome}\Pasta dos dados e dos livros"; Filename: "{app}\abrir_pasta_dos_dados.bat"
Name: "{autodesktop}\{#Nome}"; Filename: "{app}\iniciar.bat"; Tasks: mesa

[Run]
Filename: "{app}\iniciar.bat"; Description: "Abrir o aplicativo"; Flags: postinstall skipifsilent shellexec nowait

; Arquivos que o Python cria ao rodar.
[UninstallDelete]
Type: filesandordirs; Name: "{app}\backend"
Type: filesandordirs; Name: "{app}\runtime"
