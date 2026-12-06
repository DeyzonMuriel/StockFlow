from django.shortcuts import render, redirect, get_object_or_404
from django.db import IntegrityError, transaction
from django.db.models import F, Q
from django.db.models.deletion import ProtectedError
from django.core.paginator import Paginator

from .models import Produto, Categoria, Fornecedor
from .forms_produtos import ProdutoForm

def inicio(request):
    produtos_total = Produto.objects.count()
    categorias_total = Categoria.objects.count()
    fornecedores_total = Fornecedor.objects.count()

    produtos_estoque_baixo = (
        Produto.objects
        .filter(quantidade_estoque__lte=F("estoque_minimo"))
        .select_related("categoria", "fornecedor")
        .order_by("quantidade_estoque", "nome")
    )

    contexto = {
        "produtos_total": produtos_total,
        "categorias_total": categorias_total,
        "fornecedores_total": fornecedores_total,
        "estoque_baixo_total": produtos_estoque_baixo.count(),
        "produtos_estoque_baixo": produtos_estoque_baixo[:5],
    }

    return render(request, "estoque/inicio.html", contexto)


def listar_produtos(request):
    busca = request.GET.get("busca", "").strip()
    categoria_id = request.GET.get("categoria", "")
    fornecedor_id = request.GET.get("fornecedor", "")
    estoque = request.GET.get("estoque", "")

    produtos = (
        Produto.objects
        .select_related("categoria", "fornecedor")
        .all()
    )

    # Pesquisa por nome ou SKU
    if busca:
        produtos = produtos.filter(
            Q(nome__icontains=busca) |
            Q(sku__icontains=busca)
        )

    # Filtro por categoria
    if categoria_id:
        produtos = produtos.filter(categoria_id=categoria_id)

    # Filtro por fornecedor
    if fornecedor_id:
        produtos = produtos.filter(fornecedor_id=fornecedor_id)

    # Filtro por situação do estoque
    if estoque == "baixo":
        produtos = produtos.filter(
            quantidade_estoque__lte=F("estoque_minimo")
        )
    elif estoque == "normal":
        produtos = produtos.filter(
            quantidade_estoque__gt=F("estoque_minimo")
        )
    elif estoque == "zerado":
        produtos = produtos.filter(quantidade_estoque=0)

    # Paginação: 10 produtos por página
    paginador = Paginator(produtos, 10)
    pagina = paginador.get_page(request.GET.get("page"))

    # Preserva os filtros ao navegar entre páginas
    parametros = request.GET.copy()
    parametros.pop("page", None)
    filtros_query = parametros.urlencode()

    contexto = {
        "produtos": pagina,
        "categorias": Categoria.objects.all(),
        "fornecedores": Fornecedor.objects.all(),
        "busca": busca,
        "categoria_selecionada": categoria_id,
        "fornecedor_selecionado": fornecedor_id,
        "estoque_selecionado": estoque,
        "filtros_query": filtros_query,
        "total_produtos": paginador.count,
    }

    return render(
        request,
        "estoque/produtos.html",
        contexto
    )

def listar_categorias(request):
    categorias = Categoria.objects.all()

    return render(
        request,
        "estoque/categorias.html",
        {"categorias": categorias}
    )

def listar_fornecedores(request):
    fornecedores = Fornecedor.objects.all()

    return render(
        request,
        "estoque/fornecedores.html",
        {"fornecedores": fornecedores}
    )

def cadastrar_produto(request):

    if request.method == "POST":

        form = ProdutoForm(request.POST)

        if form.is_valid():

            try:
                with transaction.atomic():
                    form.save()

            except IntegrityError:
                form.add_error(
                    "sku",
                    "Este SKU já está cadastrado."
                )

            else:
                return redirect("listar_produtos")

    else:
        form = ProdutoForm()

    return render(
        request,
        "estoque/cadastrar_produto.html",
        {"form": form}
    )

def cadastrar_categoria(request):
    erro = None

    if request.method == "POST":
        nome = request.POST.get("nome", "").strip()
        descricao = request.POST.get("descricao", "").strip()

        if not nome:
            erro = "O nome da categoria é obrigatório."

        elif Categoria.objects.filter(nome__iexact=nome).exists():
            erro = "Já existe uma categoria com esse nome."

        else:
            Categoria.objects.create(
                nome=nome,
                descricao=descricao,
            )

            return redirect("listar_categorias")

    return render(
        request,
        "estoque/cadastrar_categoria.html",
        {"erro": erro},
    )

def cadastrar_fornecedor(request):
    erro = None

    if request.method == "POST":
        nome = request.POST.get("nome", "").strip()
        cnpj = request.POST.get("cnpj", "").strip() or None
        email = request.POST.get("email", "").strip()
        telefone = request.POST.get("telefone", "").strip()
        endereco = request.POST.get("endereco", "").strip()

        if not nome:
            erro = "O nome do fornecedor é obrigatório."

        else:
            try:
                Fornecedor.objects.create(
                    nome=nome,
                    cnpj=cnpj,
                    email=email,
                    telefone=telefone,
                    endereco=endereco,
                )

                return redirect("listar_fornecedores")

            except IntegrityError:
                erro = "Este CNPJ já está cadastrado."

    return render(
        request,
        "estoque/cadastrar_fornecedor.html",
        {"erro": erro},
    )
def editar_fornecedor(request, fornecedor_id):
    fornecedor = get_object_or_404(Fornecedor, pk=fornecedor_id)

    erro = None

    if request.method == "POST":
        nome = request.POST.get("nome", "").strip()
        cnpj = request.POST.get("cnpj", "").strip() or None
        email = request.POST.get("email", "").strip()
        telefone = request.POST.get("telefone", "").strip()
        endereco = request.POST.get("endereco", "").strip()

        if not nome:
            erro = "O nome do fornecedor é obrigatório."

        elif Fornecedor.objects.filter(
            cnpj=cnpj
        ).exclude(id=fornecedor.id).exists() and cnpj:
            erro = "Este CNPJ já está cadastrado."

        else:
            fornecedor.nome = nome
            fornecedor.cnpj = cnpj
            fornecedor.email = email
            fornecedor.telefone = telefone
            fornecedor.endereco = endereco
            fornecedor.save()

            return redirect("listar_fornecedores")

    return render(
        request,
        "estoque/editar_fornecedor.html",
        {
            "fornecedor": fornecedor,
            "erro": erro,
        }
    )

def editar_categoria(request, categoria_id):
    # Busca a categoria pelo ID
    categoria = get_object_or_404(Categoria, id=categoria_id)

    erro = None

    # Verifica se o formulário foi enviado
    if request.method == "POST":

        nome = request.POST.get("nome", "").strip()
        descricao = request.POST.get("descricao", "").strip()

        # Verifica se o nome foi preenchido
        if not nome:
            erro = "O nome da categoria é obrigatório."

        # Verifica se já existe outra categoria com esse nome
        elif Categoria.objects.filter(
            nome__iexact=nome
        ).exclude(id=categoria.id).exists():

            erro = "Já existe uma categoria com esse nome."

        else:
            try:
                # Atualiza os dados da categoria
                with transaction.atomic():
                    categoria.nome = nome
                    categoria.descricao = descricao
                    categoria.save()

                return redirect("listar_categorias")

            except IntegrityError:
                erro = "Não foi possível atualizar a categoria."

    return render(
        request,
        "estoque/editar_categoria.html",
        {
            "categoria": categoria,
            "erro": erro,
        }
    )
def editar_produto(request, produto_id):

    produto = get_object_or_404(Produto, pk=produto_id)

    if request.method == "POST":

        form = ProdutoForm(request.POST, instance=produto)

        if form.is_valid():

            try:
                with transaction.atomic():
                    form.save()

            except IntegrityError:
                form.add_error(
                    "sku",
                    "Este SKU já está sendo utilizado por outro produto."
                )

            else:
                return redirect("listar_produtos")

    else:
        form = ProdutoForm(instance=produto)

    return render(
        request,
        "estoque/editar_produto.html",
        {
            "form": form,
            "produto": produto,
        }
    )

def excluir_produto(request, produto_id):

    if request.method == "POST":
        produto = get_object_or_404(Produto, pk=produto_id)

        produto.delete()

    return redirect("listar_produtos")
def excluir_categoria(request, categoria_id):
    categoria = get_object_or_404(Categoria, pk=categoria_id)

    if request.method != "POST":
        return redirect("listar_categorias")

    try:
        categoria.delete()

    except ProtectedError:
        categorias = Categoria.objects.all()

        return render(
            request,
            "estoque/categorias.html",
            {
                "categorias": categorias,
                "erro_exclusao": (
                    "Não é possível excluir esta categoria "
                    "porque existem produtos vinculados a ela."
                ),
            }
        )

    return redirect("listar_categorias")

def excluir_fornecedor(request, fornecedor_id):
    fornecedor = get_object_or_404(Fornecedor, pk=fornecedor_id)

    if request.method != "POST":
        return redirect("listar_fornecedores")

    try:
        fornecedor.delete()

    except ProtectedError:
        fornecedores = Fornecedor.objects.all()

        return render(
            request,
            "estoque/fornecedores.html",
            {
                "fornecedores": fornecedores,
                "erro_exclusao": (
                    "Não é possível excluir este fornecedor "
                    "porque existem produtos vinculados a ele."
                ),
            }
        )

    return redirect("listar_fornecedores")