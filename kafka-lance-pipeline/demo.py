import tempfile
import lance, pyarrow as pa
from confluent_kafka import Producer, Consumer, TopicPartition
from confluent_kafka.admin import AdminClient, NewTopic

conf = {'bootstrap.servers':'127.0.0.1:39092'}
topic = 'docs600'
admin = AdminClient(conf)
admin.create_topics([NewTopic(topic,1,1)])[topic].result(15)
p = Producer(conf)
for key in ['A:1','B:1','A:1','A:2']:
    p.produce(topic, key=key, value='doc-'+key, partition=0)
if p.flush(10): raise TimeoutError
def batch(path, fail):
    c = Consumer({**conf, 'group.id':'demo600',
        'auto.offset.reset':'earliest', 'enable.auto.commit':False,
        'enable.auto.offset.store':False})
    try:
        c.subscribe([topic])
        rows = {}
        for _ in range(4):
            m = c.poll(10)
            if m is None or m.error(): raise RuntimeError(str(m))
            rows[m.key().decode()] = m.value().decode()
        data = pa.table({'key':list(rows),'text':list(rows.values())})
        if fail:
            lance.write_dataset(data,path)
            lance.write_dataset(data,path+'-control')
        else:
            db = lance.dataset(path)
            ctrl = lance.write_dataset(data,path+'-control',mode='append')
            assert ctrl.count_rows() == 6
            print('append',ctrl.count_rows())
            db.merge_insert('key').when_not_matched_insert_all().execute(data)
            c.commit(message=m,asynchronous=False)
        db = lance.dataset(path)
        keys = sorted(db.to_table()['key'].to_pylist())
        offset = c.committed([TopicPartition(topic,0)],timeout=5)[0].offset
        assert keys == ['A:1', 'A:2', 'B:1']
        assert m.offset() == 3 and offset == (-1001 if fail else 4)
        print(m.offset(), db.count_rows(), keys, offset)
    finally:
        c.close()
with tempfile.TemporaryDirectory() as tmp:
    batch(tmp+'/docs.lance',True)
    batch(tmp+'/docs.lance',False)
