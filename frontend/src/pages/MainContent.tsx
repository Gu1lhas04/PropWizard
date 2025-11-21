import React from "react";
import { Card } from "@/components/ui/card";

const MainContent: React.FC = () => {
  return (
    <div className="p-8">
      <h2 className="text-3xl font-bold mb-6">Bem-vindo, jogador!</h2>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        <Card className="p-6 shadow-lg hover:shadow-2xl transition-shadow duration-300 bg-white cursor-pointer">
          <h3 className="text-xl font-semibold mb-2">Últimas Apostas</h3>
          <p>Verifique os seus resultados recentes.</p>
        </Card>

        <Card className="p-6 shadow-lg hover:shadow-2xl transition-shadow duration-300 bg-white cursor-pointer">
          <h3 className="text-xl font-semibold mb-2">Estatísticas de Jogadores</h3>
          <p>Consulte as métricas e previsões de desempenho.</p>
        </Card>

        <Card className="p-6 shadow-lg hover:shadow-2xl transition-shadow duration-300 bg-white cursor-pointer">
          <h3 className="text-xl font-semibold mb-2">Próximos Jogos</h3>
          <p>Veja os jogos programados e oportunidades de apostas.</p>
        </Card>
      </div>
    </div>
  );
};

export default MainContent;
