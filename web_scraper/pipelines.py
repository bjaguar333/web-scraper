import json
import os
from datetime import datetime
from itemadapter import ItemAdapter

class JsonWriterPipeline:
    def open_spider(self, spider):
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.file = open(f'data/{spider.name}/{timestamp}_output.json', 'w', encoding='utf-8')
        self.file.write('[\n')
        self.first_item = True

    def close_spider(self, spider):
        self.file.write('\n]')
        self.file.close()

    def process_item(self, item, spider):
        line = ''
        if not self.first_item:
            line = ',\n'
        line += json.dumps(ItemAdapter(item).asdict(), ensure_ascii=False, indent=2)
        self.file.write(line)
        self.first_item = False
        return item