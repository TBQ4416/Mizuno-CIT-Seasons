@echo off
call "C:\Program Files\Microsoft Visual Studio\18\Community\VC\Auxiliary\Build\vcvars64.bat" >nul
cl /nologo /O2 /fp:fast /std:c++17 /EHsc /LD /Fe:build\viz\museum.dll /Fo:build\viz\museum.obj museum.cpp
