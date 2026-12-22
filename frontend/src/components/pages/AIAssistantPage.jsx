import React from 'react';
import ChatPanel from '../ui/ChatPanel';

function AIAssistantPage({ chatLocation = null, metered = false }) {
  return (
    <div className="p-3">
      <ChatPanel location={chatLocation} metered={metered} />
    </div>
  );
}

export default AIAssistantPage;
