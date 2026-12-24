"""Dimensão nacional de UFs. Os códigos são identificadores textuais."""

from typing import NamedTuple


class UnidadeFederativa(NamedTuple):
    uf: str
    nome_uf: str
    cod_ibge: str
    regiao: str


UFS = (
    UnidadeFederativa("RO", "Rondônia", "11", "Norte"),
    UnidadeFederativa("AC", "Acre", "12", "Norte"),
    UnidadeFederativa("AM", "Amazonas", "13", "Norte"),
    UnidadeFederativa("RR", "Roraima", "14", "Norte"),
    UnidadeFederativa("PA", "Pará", "15", "Norte"),
    UnidadeFederativa("AP", "Amapá", "16", "Norte"),
    UnidadeFederativa("TO", "Tocantins", "17", "Norte"),
    UnidadeFederativa("MA", "Maranhão", "21", "Nordeste"),
    UnidadeFederativa("PI", "Piauí", "22", "Nordeste"),
    UnidadeFederativa("CE", "Ceará", "23", "Nordeste"),
    UnidadeFederativa("RN", "Rio Grande do Norte", "24", "Nordeste"),
    UnidadeFederativa("PB", "Paraíba", "25", "Nordeste"),
    UnidadeFederativa("PE", "Pernambuco", "26", "Nordeste"),
    UnidadeFederativa("AL", "Alagoas", "27", "Nordeste"),
    UnidadeFederativa("SE", "Sergipe", "28", "Nordeste"),
    UnidadeFederativa("BA", "Bahia", "29", "Nordeste"),
    UnidadeFederativa("MG", "Minas Gerais", "31", "Sudeste"),
    UnidadeFederativa("ES", "Espírito Santo", "32", "Sudeste"),
    UnidadeFederativa("RJ", "Rio de Janeiro", "33", "Sudeste"),
    UnidadeFederativa("SP", "São Paulo", "35", "Sudeste"),
    UnidadeFederativa("PR", "Paraná", "41", "Sul"),
    UnidadeFederativa("SC", "Santa Catarina", "42", "Sul"),
    UnidadeFederativa("RS", "Rio Grande do Sul", "43", "Sul"),
    UnidadeFederativa("MS", "Mato Grosso do Sul", "50", "Centro-Oeste"),
    UnidadeFederativa("MT", "Mato Grosso", "51", "Centro-Oeste"),
    UnidadeFederativa("GO", "Goiás", "52", "Centro-Oeste"),
    UnidadeFederativa("DF", "Distrito Federal", "53", "Centro-Oeste"),
)
