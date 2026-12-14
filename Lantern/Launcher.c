#include <windows.h>
#include <shellapi.h>
#include <wchar.h>
int WINAPI WinMain(HINSTANCE h,HINSTANCE p,LPSTR args,int show){
 wchar_t path[32768];
 DWORD n=GetModuleFileNameW(NULL,path,32768);
 if(!n || n>32730)return 1;
 wcscpy(wcsrchr(path,L'\\')+1,L"Studio.html");
 if((INT_PTR)ShellExecuteW(NULL,L"open",path,NULL,NULL,SW_SHOW)<=32)
 MessageBoxW(NULL,L"Extract the entire ZIP and open Studio.html in Edge.",L"Lantern Studio",MB_OK);
 return 0;
}
