import ssl
from typing import Any, Callable

from client.network import ConsultationClient


def _print_separator(char: str = "-", width: int = 72) -> None:
    print(char * width)


def _display_institution(data: dict[str, Any]) -> None:
    _print_separator("=")
    print(f" {data.get('nome', '')} ({data.get('sigla', '')})")
    _print_separator("=")
    print(f"Tipo:             {data.get('tipo', '-')}")
    print(f"Cidade:           {data.get('cidade', '-')}")
    print(f"Endereco:         {data.get('endereco', '-')}")
    print(f"Telefone publico: {data.get('telefone_publico', '-')}")
    print(f"Horario geral:    {data.get('horario_geral', '-')}")
    _print_separator("=")


def _display_records_summary(records: list[dict[str, Any]]) -> None:
    if not records:
        print("\nNenhum registro encontrado para a consulta.")
        return
    print(f"\nTotal encontrado: {len(records)} registro(s)\n")
    _print_separator()
    print(f"{'ID':<10} {'CATEGORIA':<13} {'STATUS':<22} {'TITULO'}")
    _print_separator()
    for item in records:
        print(
            f"{str(item.get('id', '')):<10} "
            f"{str(item.get('categoria', '')):<13} "
            f"{str(item.get('status', '')):<22} "
            f"{str(item.get('titulo', ''))}"
        )
    _print_separator()


def _display_record_detail(record: dict[str, Any]) -> None:
    _print_separator("=")
    print(f"[{record.get('id', '')}] {record.get('titulo', '')}")
    _print_separator("=")
    print(f"Categoria:        {record.get('categoria', '-')}")
    print(f"Status:           {record.get('status', '-')}")
    print(f"Horario:          {record.get('horario', '-')}")
    print(f"Local:            {record.get('local', '-')}")
    print(f"Requisitos:       {record.get('requisitos', '-')}")
    print(f"Telefone publico: {record.get('telefone_publico', '-')}")
    print(f"Atualizado em:    {record.get('atualizado_em', '-')}")
    _print_separator("=")


def _execute_request(
    client: ConsultationClient,
    action: str,
    renderer: Callable[[Any], None],
    **params: Any,
) -> None:
    try:
        response = client.request(action, **params)
    except FileNotFoundError as exc:
        print(f"\nErro de configuracao: {exc}")
        return
    except ssl.SSLError as exc:
        print(f"\nErro de seguranca TLS: {exc}")
        return
    except (ConnectionError, TimeoutError, OSError) as exc:
        print(f"\nErro de comunicacao com o servidor: {exc}")
        return

    if response.get("status") != "ok":
        print(f"\nServidor retornou erro: {response.get('mensagem', 'Falha desconhecida.')}")
        return

    renderer(response.get("data"))


def _action_info(client: ConsultationClient) -> None:
    _execute_request(client, "info", _display_institution)


def _action_list_all(client: ConsultationClient) -> None:
    _execute_request(client, "listar", _display_records_summary)


def _action_filter_category(client: ConsultationClient) -> None:
    try:
        cat_response = client.request("categorias")
    except (FileNotFoundError, ssl.SSLError, ConnectionError, TimeoutError, OSError) as exc:
        print(f"\nNao foi possivel carregar categorias: {exc}")
        return

    if cat_response.get("status") == "ok":
        categories = ", ".join(cat_response.get("data", []))
        print(f"\nCategorias disponiveis: {categories}")

    category = input("Digite a categoria desejada: ").strip()
    if not category:
        print("\nCategoria nao informada.")
        return
    _execute_request(client, "filtrar", _display_records_summary, categoria=category)


def _action_search(client: ConsultationClient) -> None:
    term = input("Digite o termo de busca (ex: medula, Praca, O-, sabado): ").strip()
    if not term:
        print("\nTermo nao informado.")
        return
    _execute_request(client, "buscar", _display_records_summary, termo=term)


def _action_detail(client: ConsultationClient) -> None:
    record_id = input("Digite o ID do registro (ex: REG-001): ").strip()
    if not record_id:
        print("\nID nao informado.")
        return
    _execute_request(client, "detalhar", _display_record_detail, id=record_id)


def run_cli() -> None:
    client = ConsultationClient()
    menu_actions: dict[str, tuple[str, Callable[[ConsultationClient], None]]] = {
        "1": ("Dados gerais da instituicao (HEMOGO)", _action_info),
        "2": ("Listar todos os servicos, campanhas e unidades", _action_list_all),
        "3": ("Filtrar registros por categoria", _action_filter_category),
        "4": ("Buscar por palavra-chave", _action_search),
        "5": ("Consultar detalhes de um registro por ID", _action_detail),
    }

    while True:
        print("\n=== SISTEMA DE CONSULTA SEGURA - HEMOGO ===")
        for key, (label, _) in menu_actions.items():
            print(f"{key} - {label}")
        print("0 - Sair")

        choice = input("\nEscolha uma opcao: ").strip()
        if choice == "0":
            print("Encerrando cliente.")
            break

        selected = menu_actions.get(choice)
        if selected is None:
            print("Opcao invalida. Tente novamente.")
            continue

        _, action_fn = selected
        action_fn(client)


if __name__ == "__main__":
    run_cli()
