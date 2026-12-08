import re
from django import forms
from .models import Fornecedor

def validar_cnpj(cnpj):
    numeros = re.sub(r"\D", "", cnpj)

    if len(numeros) != 14:
        raise forms.ValidationError("O CNPJ deve conter 14 dígitos.")

    if numeros == numeros[0] * 14:
        raise forms.ValidationError("Informe um CNPJ válido.")

    def calcular_digito(base, pesos):
        soma = sum(
            int(numero) * peso
            for numero, peso in zip(base, pesos)
        )
        resto = soma % 11
        return "0" if resto < 2 else str(11 - resto)

    primeiro = calcular_digito(
        numeros[:12],
        [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    )

    segundo = calcular_digito(
        numeros[:12] + primeiro,
        [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    )

    if numeros[-2:] != primeiro + segundo:
        raise forms.ValidationError("O CNPJ informado é inválido.")

    return numeros


class FornecedorForm(forms.ModelForm):

    class Meta:
        model = Fornecedor

        fields = [
            "nome",
            "cnpj",
            "email",
            "telefone",
            "endereco",
        ]

        labels = {
            "nome": "Nome do fornecedor",
            "cnpj": "CNPJ",
            "email": "E-mail",
            "telefone": "Telefone",
            "endereco": "Endereço",
        }

        widgets = {
            "endereco": forms.Textarea(attrs={"rows": 3}),
        }

    def clean_nome(self):
        nome = self.cleaned_data["nome"].strip()

        if not nome:
            raise forms.ValidationError(
                "O nome do fornecedor é obrigatório."
            )

        return nome

    def clean_cnpj(self):
        cnpj = self.cleaned_data.get("cnpj")

        if not cnpj:
            return None

        return validar_cnpj(cnpj)
