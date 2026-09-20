import React from 'react';
import { Brain, MessageSquare } from 'lucide-react';
import ChatPanel from '../ui/ChatPanel';
import AuroraScoreWidget from '../ui/AuroraScoreWidget';

function AIAssistantPage({ snapshot, tier, chatLocation = null }) {
  const aurora = snapshot?.aurora;

  return (
    <div className="space-y-4 p-4 md:p-2">
      <div className="flex items-center gap-3 mb-2">
        <Brain className="w-7 h-7 text-pink-400" />
        <h2 className="text-2xl font-bold">AI Assistant</h2>
      </div>

      <AuroraScoreWidget aurora={aurora} tier={tier} />

      <div className="bg-slate-800/70 backdrop-blur-sm rounded-xl p-4 md:p-6 border border-purple-500/45">
        <h3 className="text-base font-semibold mb-4 text-purple-400 flex items-center gap-2">
          <MessageSquare className="w-5 h-5" /> Chat
        </h3>
        <ChatPanel location={chatLocation} />
      </div>
    </div>
  );
}

export default AIAssistantPage;
