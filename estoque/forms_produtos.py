
from django import forms
from .models import Produto


class ProdutoForm(forms.ModelForm):

    class Meta:
        model = Produto

        fields = [
            "nome",
            "sku",
            "descricao",
            "preco",
            "quantidade_estoque",
            "estoque_minimo",
            "categoria",
            "fornecedor",
        ]

        labels = {
            "nome": "Nome do produto",
            "sku": "SKU",
            "descricao": "Descrição",
            "preco": "Preço (R$)",
            "quantidade_estoque": "Quantidade em estoque",
            "estoque_minimo": "Estoque mínimo",
            "categoria": "Categoria",
            "fornecedor": "Fornecedor",
        }

        help_texts = {
            "sku": "Código único utilizado para identificar o produto.",
            "estoque_minimo": "Quantidade que será usada como limite para alertas de estoque baixo.",
        }

        widgets = {
            "nome": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Ex.: Teclado mecânico",
            }),

            "sku": forms.TextInput(attrs={
                "class": "form-control",
                "placeholder": "Ex.: PROD-001",
            }),

            "descricao": forms.Textarea(attrs={
                "class": "form-control",
                "rows": 4,
                "placeholder": "Descreva as características do produto...",
            }),

            "preco": forms.NumberInput(attrs={
                "class": "form-control",
                "min": "0",
                "step": "0.01",
                "placeholder": "0,00",
            }),

            "quantidade_estoque": forms.NumberInput(attrs={
                "class": "form-control",
                "min": "0",
                "step": "1",
                "placeholder": "0",
            }),

            "estoque_minimo": forms.NumberInput(attrs={
                "class": "form-control",
                "min": "0",
                "step": "1",
                "placeholder": "0",
            }),

            "categoria": forms.Select(attrs={
                "class": "form-control",
            }),

            "fornecedor": forms.Select(attrs={
                "class": "form-control",
            }),
        }
