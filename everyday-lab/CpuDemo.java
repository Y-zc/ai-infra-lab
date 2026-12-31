public class CpuDemo {
    static volatile long result;
    static void work() {
        long until = System.nanoTime() + 12_000_000_000L;
        long n = 1;
        while (System.nanoTime() - until < 0) {
            for (int i = 0; i < 10000; i++) n = n * 31 + i;
            result = n;
        }
    }
    public static void main(String[] args) throws InterruptedException {
        Thread busy = new Thread(CpuDemo::work, "demo-busy");
        busy.start();
        busy.join();
    }
}
