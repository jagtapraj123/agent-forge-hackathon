import { PrismaClient } from "@prisma/client";

const prisma = new PrismaClient();

async function main() {
  await prisma.order.deleteMany();

  await prisma.order.createMany({
    data: [
      {
        customerName: "Acme Corp",
        customerEmail: "buyer@acme.example",
        shippingAddress: "100 Industrial Way, Austin, TX 78701",
        sku: "WIDGET-001",
        quantity: 50,
        unitPrice: 12.5,
        shippingMethod: "Standard",
        status: "ordered",
      },
      {
        customerName: "Bright Retail",
        customerEmail: "orders@bright.example",
        shippingAddress: "22 Market St, Seattle, WA 98101",
        sku: "GADGET-200",
        quantity: 10,
        unitPrice: 89.99,
        shippingMethod: "Express",
        status: "available",
      },
      {
        customerName: "North Supply",
        customerEmail: "procurement@north.example",
        shippingAddress: "5 Harbor Rd, Boston, MA 02108",
        sku: "PART-77",
        quantity: 200,
        unitPrice: 4.25,
        shippingMethod: "Overnight",
        status: "packed",
      },
    ],
  });

  console.log("Seeded sample orders.");
}

main()
  .catch((e) => {
    console.error(e);
    process.exit(1);
  })
  .finally(() => prisma.$disconnect());
