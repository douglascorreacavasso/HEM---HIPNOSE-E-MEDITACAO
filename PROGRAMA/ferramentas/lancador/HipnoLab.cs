// HIPNO-LAB.exe - lançador do programa no Windows (revisão 15/11).
// Pedido do doug: "tem que ser do tipo executável no Windows" com o ícone do programa.
// O .exe fica na pasta do programa, leva o ícone embutido e abre o HIPNO-LAB sem
// janela preta: usa o Python da própria pasta (.venv\Scripts\pythonw.exe). Se a
// .venv ainda não existe (primeira vez), roda o INICIAR.bat, que instala tudo.
// Compilar (o compilador já vem no Windows 10/11, .NET Framework 4):
//   C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe /nologo /target:winexe
//     /win32icon:app\web\icone.ico /out:HIPNO-LAB.exe ferramentas\lancador\HipnoLab.cs
using System;
using System.Diagnostics;
using System.IO;
using System.Windows.Forms;

[assembly: System.Reflection.AssemblyTitle("HIPNO-LAB")]
[assembly: System.Reflection.AssemblyProduct("HIPNO-LAB - Estudio de Transe")]
[assembly: System.Reflection.AssemblyDescription("Laboratorio de hipnose e transe (offline)")]
[assembly: System.Reflection.AssemblyVersion("1.0.0.0")]

static class HipnoLab
{
    [STAThread]
    static void Main(string[] args)
    {
        string pasta = AppDomain.CurrentDomain.BaseDirectory;
        string pyw = Path.Combine(pasta, ".venv", "Scripts", "pythonw.exe");
        string main = Path.Combine(pasta, "app", "main.py");
        try
        {
            if (File.Exists(pyw) && File.Exists(main))
            {
                var p = new ProcessStartInfo(pyw, "\"" + main + "\"");
                p.WorkingDirectory = pasta;
                p.UseShellExecute = false;
                Process.Start(p);
                return;
            }
            string bat = Path.Combine(pasta, "INICIAR.bat");
            if (File.Exists(bat))
            {
                var p = new ProcessStartInfo(bat);
                p.WorkingDirectory = pasta;
                p.UseShellExecute = true;
                Process.Start(p);
                return;
            }
            MessageBox.Show("Não encontrei o programa nesta pasta:\n" + pasta, "HIPNO-LAB",
                            MessageBoxButtons.OK, MessageBoxIcon.Warning);
        }
        catch (Exception e)
        {
            MessageBox.Show("Não consegui abrir o HIPNO-LAB:\n" + e.Message, "HIPNO-LAB",
                            MessageBoxButtons.OK, MessageBoxIcon.Error);
        }
    }
}
