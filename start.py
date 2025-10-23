import os
import subprocess
import time
import sys
import importlib.util

def check_dependency(package_name):
    return importlib.util.find_spec(package_name) is not None

def install_dependencies():
    required_packages = ['boto3', 'requests']
    missing_packages = [pkg for pkg in required_packages if not check_dependency(pkg)]
    
    if missing_packages:
        print(f"\nInstalando dependências necessárias: {', '.join(missing_packages)}...")
        
        cmd = f"pip3 install {' '.join(missing_packages)}"
        process = subprocess.run(cmd, shell=True, capture_output=True, text=True)
        
        if process.returncode != 0:
            print("Erro ao instalar dependências. Por favor, instale manualmente:")
            print(f"pip3 install {' '.join(missing_packages)}")
            print("\nOu execute:")
            print("pip3 install -r requirements.txt")
            return False
        
        print("Dependências instaladas com sucesso!")
    
    return True

def run_command(command, description=None):
    if description:
        print(f"\n{description}...")
    
    process = subprocess.run(command, shell=True, capture_output=True, text=True)
    
    if process.returncode != 0:
        print(f"Erro ao executar o comando: {command}")
        print(f"Saída de erro: {process.stderr}")
        return False
    
    return True

def main():
    print("=== Iniciando o ambiente File Ingestor ===\n")
    
    if not install_dependencies():
        print("Falha ao instalar dependências. Abortando.")
        return
    
    if not run_command("docker-compose up -d", "Iniciando o LocalStack"):
        print("Falha ao iniciar o LocalStack. Verifique se o Docker está em execução.")
        return
    
    print("Aguardando o LocalStack iniciar...")
    time.sleep(10)
    
    if not run_command("python3 scripts/setup.py", "Configurando recursos AWS"):
        print("Falha ao configurar os recursos AWS.")
        return
    
    print("\n=== Ambiente iniciado com sucesso! ===")
    print("\nPara testar o fluxo completo, execute:")
    print("python3 scripts/test.py")
    
    print("\nPara encerrar o ambiente, execute:")
    print("docker-compose down")

if __name__ == "__main__":
    main()