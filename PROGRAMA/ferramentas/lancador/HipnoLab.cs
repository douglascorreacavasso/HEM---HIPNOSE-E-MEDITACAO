// HIPNO-LAB.exe - lançador do programa no Windows (revisão 15/11).
// Pedido do doug: "tem que ser do tipo executável no Windows" com o ícone do programa.
// O .exe fica na pasta do programa, leva o ícone embutido e abre o HIPNO-LAB sem
// janela preta: usa o Python da própria pasta (.venv\Scripts\pythonw.exe). Se a
// Se o ambiente falha na conferência, roda o INICIAR.bat para reparar.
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
    static bool Conferir(string pasta)
    {
        string py = Path.Combine(pasta, ".venv", "Scripts", "python.exe");
        string instalar = Path.Combine(pasta, "instalar.py");
        if (!File.Exists(py) || !File.Exists(instalar)) return false;
        try
        {
            var info = new ProcessStartInfo(py, "\"" + instalar + "\" --verificar-inicio");
            info.WorkingDirectory = pasta;
            info.UseShellExecute = false;
            info.CreateNoWindow = true;
            using (var processo = Process.Start(info))
            {
                if (processo == null) return false;
                if (!processo.WaitForExit(60000))
                {
                    try { processo.Kill(); processo.WaitForExit(3000); }
                    catch (InvalidOperationException) { }
                    return false;
                }
                return processo.ExitCode == 0;
            }
        }
        catch (Exception)
        {
            return false; // O BAT apresenta diagnóstico e reparação.
        }
    }

    [STAThread]
    static void Main(string[] args)
    {
        string pasta = AppDomain.CurrentDomain.BaseDirectory;
        string pyw = Path.Combine(pasta, ".venv", "Scripts", "pythonw.exe");
        string main = Path.Combine(pasta, "app", "main.py");
        try
        {
            if (File.Exists(pyw) && File.Exists(main) && Conferir(pasta))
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
