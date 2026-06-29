# pragma pylint: disable=missing-docstring, invalid-name
from freqtrade.strategy import IStrategy, IntParameter
from pandas import DataFrame
import talib.abstract as ta


class RsiMeanReversionBasketV2(IStrategy):
    """
    RSI MEAN REVERSION — CESTA DE CRIPTO — VERSÃO 2 (STOP FIXO).

    O QUE MUDOU EM RELAÇÃO À V1 (e POR QUÊ):
      No walk-forward da V1, o hyperopt escolheu um stop-loss de -28,5%, ou
      seja, praticamente DESLIGOU a rede de segurança. No teste out-of-sample
      (2025, ano de queda), trades que davam errado ficavam abertos sangrando
      até -11% antes de fechar. Resultado: -11% out-of-sample.

      Diagnóstico: dar o stop-loss para o otimizador ajustar foi o erro. O
      otimizador SEMPRE tende a afrouxar o stop, porque no passado isso quase
      sempre melhora o número — ele não sabe que está vendendo seguro contra
      um futuro que nunca viu.

      Correção: o STOP-LOSS agora é FIXO em -5% e NÃO entra no hyperopt. É uma
      regra de segurança nossa, inegociável. O trailing também sai da
      otimização. O hyperopt só ajusta os limiares de RSI.

    NÚCLEO (inalterado): RSI mean reversion numa cesta de cripto líquida.
    O edge da V1 era real (motor de ROI acertou ~81%); o problema era só o
    risco escondido no stop. Esta versão preserva o edge e devolve a proteção.

    WALK-FORWARD (note os spaces: SEM stoploss, SEM trailing):
      Treino:  hyperopt --timerange 20220101-20250101 --spaces buy sell
               --hyperopt-loss SortinoHyperOptLoss -e 200 -j 2
      Teste:   backtesting --timerange 20250101-
      Critério: profit factor > 1 e drawdown controlado NO TESTE.
    """

    INTERFACE_VERSION = 3

    timeframe = "1h"

    process_only_new_candles = True

    can_short = False  # spot long-only

    # Otimizáveis: APENAS os limiares de RSI
    rsi_entry = IntParameter(15, 40, default=30, space="buy", optimize=True)
    rsi_exit = IntParameter(45, 70, default=55, space="sell", optimize=True)

    # ----------------------------------------------------------------
    # GESTÃO DE RISCO — FIXA, fora do alcance do otimizador
    # ----------------------------------------------------------------

    minimal_roi = {
        "0": 0.03,
        "120": 0.015,
        "360": 0
    }

    # STOP FIXO. Regra de segurança inegociável. NÃO incluir no --spaces.
    stoploss = -0.05

    # Trailing desligado (queremos saídas rápidas e pequenas; e não deixar o
    # otimizador mexer aqui).
    trailing_stop = False

    startup_candle_count = 210

    def populate_indicators(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        dataframe["rsi"] = ta.RSI(dataframe, timeperiod=14)
        dataframe["ema200"] = ta.EMA(dataframe, timeperiod=200)
        return dataframe

    def populate_entry_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        dataframe.loc[
            (
                (dataframe["rsi"] < self.rsi_entry.value)
                & (dataframe["close"] > dataframe["ema200"])
                & (dataframe["volume"] > 0)
            ),
            "enter_long",
        ] = 1
        return dataframe

    def populate_exit_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        dataframe.loc[
            (
                (dataframe["rsi"] > self.rsi_exit.value)
                & (dataframe["volume"] > 0)
            ),
            "exit_long",
        ] = 1
        return dataframe
