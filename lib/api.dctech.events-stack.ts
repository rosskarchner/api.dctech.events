import * as cdk from 'aws-cdk-lib';
import * as lambda from 'aws-cdk-lib/aws-lambda';
import * as events from 'aws-cdk-lib/aws-events';
import * as targets from 'aws-cdk-lib/aws-events-targets';
import { Construct } from 'constructs';
import { WikiEventsTable } from './constructs/table';
import { WikiApi } from './constructs/api';

export class ApiDctechEventsStack extends cdk.Stack {
  constructor(scope: Construct, id: string, props?: cdk.StackProps) {
    super(scope, id, props);

    // 1. DynamoDB Table
    const tableConstruct = new WikiEventsTable(this, 'WikiEventsTableConstruct');
    const table = tableConstruct.table;

    // 2. Shared Lambda Layer
    const sharedLayer = new lambda.LayerVersion(this, 'SharedLayer', {
      code: lambda.Code.fromAsset('lambda/layer'),
      compatibleRuntimes: [lambda.Runtime.PYTHON_3_12],
      description: 'Shared helpers for WikiEvents API',
    });

    // 3. API Gateway HTTP API
    const apiConstruct = new WikiApi(this, 'WikiApiConstruct', {
      table: table,
      sharedLayer: sharedLayer,
      userPoolId: 'us-east-1_8Ay4dTt8j',
      userPoolClientId: '58j1h73i72v1kaim503bk2amgb', // Actual client ID for dctech-events-web
    });

    // 4. Aggregator Lambda
    const aggregatorFn = new lambda.Function(this, 'AggregatorFn', {
      runtime: lambda.Runtime.PYTHON_3_12,
      code: lambda.Code.fromAsset('lambda/aggregator'),
      handler: 'run.handler',
      timeout: cdk.Duration.minutes(5),
      memorySize: 512,
      environment: {
        TABLE_NAME: table.tableName,
      },
      layers: [sharedLayer],
    });

    // Grant permissions
    table.grantReadWriteData(aggregatorFn);

    // 5. EventBridge Rule (Hourly Trigger)
    new events.Rule(this, 'HourlyAggregationRule', {
      schedule: events.Schedule.cron({ minute: '0' }),
      targets: [new targets.LambdaFunction(aggregatorFn)],
    });

    // Output API URL
    new cdk.CfnOutput(this, 'ApiUrl', {
      value: apiConstruct.httpApi.url ?? 'None',
    });
  }
}
